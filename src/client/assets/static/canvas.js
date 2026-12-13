(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token") || sessionStorage.getItem("pr_token") || "";
    const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsBase = `${wsProtocol}//${window.location.host}`;

    if (token) sessionStorage.setItem("pr_token", token);
    if (window.location.search) {
        window.history.replaceState({ canvas: true }, "", window.location.pathname);
    }

    window.history.pushState({ canvasActive: true }, "", window.location.pathname);
    window.addEventListener("popstate", () => {
        goHome();
    });


    if (!token) {
        window.location.href = "/";
        return;
    }

    const BOARD_WIDTH = 512;
    const BOARD_HEIGHT = 512;
    const CELL_MIN = 2.0;
    const CELL_MAX = 40.0;
    const CELL_DEFAULT = 6.0;
    const OP_BOARD_INIT = 0x01;
    const OP_PIXELS_BATCH = 0x02;

    const PALETTE = [
        "#FFFFFF", "#D4D7D9", "#898D90", "#515252", "#000000", "#BE0039",
        "#FF3881", "#FF99AA", "#FFFB00", "#FFF8B8", "#94B3FF", "#3690EA",
        "#51E9F4", "#7EED56", "#FFB470", "#6D482F", "#6D001A", "#FF0000",
        "#FF9100", "#00861D", "#00CC00", "#0C50CE", "#7F189E", "#B44AC0"
    ];

    const PALETTE_U32 = Uint32Array.from(PALETTE, (hex) => {
        const r = parseInt(hex.slice(1, 3), 16);
        const g = parseInt(hex.slice(3, 5), 16);
        const b = parseInt(hex.slice(5, 7), 16);
        return (255 << 24) | (b << 16) | (g << 8) | r;
    });

    const boardIndices = new Uint8Array(BOARD_WIDTH * BOARD_HEIGHT);
    const offscreen = Object.assign(document.createElement("canvas"), {
        width: BOARD_WIDTH,
        height: BOARD_HEIGHT
    });
    const offCtx = offscreen.getContext("2d");
    const imgData = offCtx.createImageData(BOARD_WIDTH, BOARD_HEIGHT);
    const imgU32 = new Uint32Array(imgData.data.buffer);

    const viewport = document.getElementById("viewport");
    const ctx = viewport.getContext("2d", { alpha: false });

    const dom = {
        loadingOverlay: document.getElementById("loading-overlay"),
        loadingText: document.getElementById("loading-text"),
        cooldownBadge: document.getElementById("cooldown-badge"),
        cooldownSec: document.getElementById("cooldown-sec"),
        zoomBadge: document.getElementById("zoom-badge"),
        errorBanner: document.getElementById("error-banner"),
        brushBtn: document.getElementById("tool-brush"),
        pipetteBtn: document.getElementById("tool-pipette"),
        paletteGrid: document.getElementById("palette-grid")
    };

    const state = {
        viewW: window.innerWidth,
        viewH: window.innerHeight,
        ready: false,
        cell: CELL_DEFAULT,
        offsetX: 0,
        offsetY: 0,
        userMoved: false,
        pointerDown: false,
        dragging: false,
        downX: 0,
        downY: 0,
        dragStartX: 0,
        dragStartY: 0,
        hoverCell: null,
        colorIdx: 4,
        pipette: false,
        cooldownSeconds: 1,
        cooldownDeadline: 0,
        lastClickTime: 0,
        lastClickCell: null,
        needsRedraw: true,
        ws: null,
        stopped: false,
        backoff: 1000
    };

    const pendingPlacements = new Map();

    const clamp = (val, lo, hi) => Math.max(lo, Math.min(hi, val));

    function showError(msg) {
        dom.errorBanner.textContent = msg || "";
        dom.errorBanner.style.display = msg ? "block" : "none";
    }

    function setPixel(pos, idx) {
        boardIndices[pos] = idx;
        imgU32[pos] = PALETTE_U32[idx] || PALETTE_U32[0];
    }

    function flushBuffer() {
        offCtx.putImageData(imgData, 0, 0);
        state.needsRedraw = true;
    }

    function setToolPipette(enabled) {
        state.pipette = enabled;
        dom.brushBtn.classList.toggle("active", !enabled);
        dom.pipetteBtn.classList.toggle("active", enabled);
        viewport.classList.toggle("pipette", enabled);
    }

    function selectColor(idx) {
        state.colorIdx = idx;
        const swatches = dom.paletteGrid.children;
        for (let i = 0; i < swatches.length; i++) {
            swatches[i].classList.toggle("selected", i === idx);
        }
    }

    PALETTE.forEach((hex, idx) => {
        const btn = document.createElement("div");
        btn.className = idx === state.colorIdx ? "swatch selected" : "swatch";
        btn.style.backgroundColor = hex;
        btn.dataset.idx = idx;
        dom.paletteGrid.appendChild(btn);
    });

    dom.paletteGrid.addEventListener("click", (e) => {
        const swatch = e.target.closest(".swatch");
        if (swatch) selectColor(Number(swatch.dataset.idx));
    });

    dom.brushBtn.addEventListener("click", () => setToolPipette(false));
    dom.pipetteBtn.addEventListener("click", () => setToolPipette(true));

    function goHome() {
        state.stopped = true;
        state.ws?.close();
        window.location.href = "/";
    }

    document.getElementById("home-btn").addEventListener("click", goHome);
    document.getElementById("brand-btn").addEventListener("click", goHome);

    function clampOffset(ox, oy, c) {
        const boardW = BOARD_WIDTH * c;
        const boardH = BOARD_HEIGHT * c;
        const marginX = Math.min(512.0, boardW * 0.5, state.viewW * 0.45);
        const marginY = Math.min(512.0, boardH * 0.5, state.viewH * 0.45);
        return [
            clamp(ox, marginX - boardW, state.viewW - marginX),
            clamp(oy, marginY - boardH, state.viewH - marginY)
        ];
    }

    function updateView(newOx, newOy, newCell = state.cell) {
        state.cell = newCell;
        [state.offsetX, state.offsetY] = clampOffset(newOx, newOy, state.cell);
        dom.zoomBadge.textContent = `${Math.round((state.cell / CELL_DEFAULT) * 100)}%`;
        state.needsRedraw = true;
    }

    function centerBoard(c = state.cell) {
        updateView((state.viewW - BOARD_WIDTH * c) / 2, (state.viewH - BOARD_HEIGHT * c) / 2, c);
    }

    function zoomAt(px, py, factor) {
        state.userMoved = true;
        const newCell = clamp(state.cell * factor, CELL_MIN, CELL_MAX);
        if (newCell === state.cell) return;
        const ratio = newCell / state.cell;
        updateView(px - (px - state.offsetX) * ratio, py - (py - state.offsetY) * ratio, newCell);
    }

    function getLocalCoords(e) {
        const rect = viewport.getBoundingClientRect();
        return { lx: e.clientX - rect.left, ly: e.clientY - rect.top };
    }

    function screenToCell(lx, ly) {
        const x = Math.floor((lx - Math.round(state.offsetX)) / state.cell);
        const y = Math.floor((ly - Math.round(state.offsetY)) / state.cell);
        return x >= 0 && x < BOARD_WIDTH && y >= 0 && y < BOARD_HEIGHT ? { x, y } : null;
    }

    function resizeCanvas() {
        const rect = viewport.getBoundingClientRect();
        state.viewW = rect.width || window.innerWidth;
        state.viewH = rect.height || window.innerHeight;

        const dpr = window.devicePixelRatio || 1;
        viewport.width = Math.round(state.viewW * dpr);
        viewport.height = Math.round(state.viewH * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

        if (!state.userMoved) centerBoard(state.cell);
        else updateView(state.offsetX, state.offsetY, state.cell);
    }

    window.addEventListener("resize", resizeCanvas);
    resizeCanvas();

    function renderLoop() {
        const now = performance.now();
        if (state.cooldownDeadline > now) {
            dom.cooldownSec.textContent = String(Math.ceil((state.cooldownDeadline - now) / 1000));
            dom.cooldownBadge.classList.add("visible");
        } else {
            dom.cooldownBadge.classList.remove("visible");
        }

        if (state.needsRedraw) {
            state.needsRedraw = false;
            ctx.fillStyle = "#E2E5E9";
            ctx.fillRect(0, 0, state.viewW, state.viewH);

            if (state.ready) {
                const drawX = Math.round(state.offsetX);
                const drawY = Math.round(state.offsetY);
                const bw = BOARD_WIDTH * state.cell;
                const bh = BOARD_HEIGHT * state.cell;

                ctx.save();
                ctx.shadowColor = "rgba(0, 0, 0, 0.22)";
                ctx.shadowBlur = 18;
                ctx.fillStyle = "#FFFFFF";
                ctx.fillRect(drawX - 2, drawY - 2, bw + 4, bh + 4);
                ctx.restore();

                ctx.strokeStyle = "#4A2535";
                ctx.lineWidth = 2;
                ctx.strokeRect(drawX - 1, drawY - 1, bw + 2, bh + 2);

                ctx.imageSmoothingEnabled = false;
                ctx.drawImage(offscreen, drawX, drawY, bw, bh);

                if (state.hoverCell && !state.dragging) {
                    const { x, y } = state.hoverCell;
                    const isBlack = boardIndices[y * BOARD_WIDTH + x] === 4;
                    ctx.strokeStyle = isBlack ? "rgba(255, 255, 255, 0.9)" : "rgba(28, 25, 23, 0.75)";
                    ctx.lineWidth = 1.5;
                    ctx.strokeRect(
                        drawX + x * state.cell + 0.5,
                        drawY + y * state.cell + 0.5,
                        Math.max(1, state.cell - 1),
                        Math.max(1, state.cell - 1)
                    );
                }
            }
        }
        requestAnimationFrame(renderLoop);
    }

    requestAnimationFrame(renderLoop);

    viewport.addEventListener("wheel", (e) => {
        e.preventDefault();
        const { lx, ly } = getLocalCoords(e);
        zoomAt(lx, ly, e.deltaY < 0 ? 1.15 : 1 / 1.15);
    }, { passive: false });

    viewport.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        state.pointerDown = true;
        state.dragging = false;
        state.downX = state.dragStartX = e.clientX;
        state.downY = state.dragStartY = e.clientY;
        viewport.setPointerCapture(e.pointerId);
    });

    viewport.addEventListener("pointermove", (e) => {
        if (state.pointerDown) {
            if (!state.dragging) {
                if (Math.hypot(e.clientX - state.downX, e.clientY - state.downY) < 3) return;
                state.dragging = true;
                state.userMoved = true;
                viewport.classList.add("grabbing");
                state.needsRedraw = true;
            }
            const dx = e.clientX - state.dragStartX;
            const dy = e.clientY - state.dragStartY;
            state.dragStartX = e.clientX;
            state.dragStartY = e.clientY;
            updateView(state.offsetX + dx, state.offsetY + dy, state.cell);
            return;
        }

        const { lx, ly } = getLocalCoords(e);
        const nextHover = screenToCell(lx, ly);
        if (nextHover?.x !== state.hoverCell?.x || nextHover?.y !== state.hoverCell?.y) {
            state.hoverCell = nextHover;
            state.needsRedraw = true;
        }
    });

    function stopDrag(e) {
        if (!state.pointerDown && !state.dragging) return;
        state.pointerDown = false;
        if (state.dragging) {
            state.dragging = false;
            viewport.classList.remove("grabbing");
        }
        if (e && viewport.hasPointerCapture(e.pointerId)) {
            viewport.releasePointerCapture(e.pointerId);
        }
        if (e) {
            const { lx, ly } = getLocalCoords(e);
            state.hoverCell = screenToCell(lx, ly);
        }
        state.needsRedraw = true;
    }

    viewport.addEventListener("pointerup", stopDrag);
    viewport.addEventListener("pointercancel", stopDrag);
    viewport.addEventListener("pointerleave", () => {
        state.hoverCell = null;
        state.needsRedraw = true;
    });

    function tryPlacePixel(pos) {
        if (!state.ready || state.pipette || performance.now() < state.cooldownDeadline) return;
        if (state.ws?.readyState !== WebSocket.OPEN) return;

        const cellPos = pos.y * BOARD_WIDTH + pos.x;
        const prevColorIdx = boardIndices[cellPos];
        if (prevColorIdx === state.colorIdx) return;

        pendingPlacements.set(cellPos, prevColorIdx);
        setPixel(cellPos, state.colorIdx);
        flushBuffer();

        state.cooldownDeadline = performance.now() + state.cooldownSeconds * 1000;
        showError(null);

        state.ws.send(JSON.stringify({
            type: "place_pixel",
            x: pos.x,
            y: pos.y,
            color: PALETTE[state.colorIdx]
        }));
    }

    viewport.addEventListener("click", (e) => {
        if (!state.ready) return;
        const { lx, ly } = getLocalCoords(e);
        const pos = screenToCell(lx, ly);
        if (!pos) return;

        if (state.pipette) {
            selectColor(boardIndices[pos.y * BOARD_WIDTH + pos.x]);
            showError(null);
            return;
        }

        const now = performance.now();
        const isSame = state.lastClickCell?.x === pos.x && state.lastClickCell?.y === pos.y;
        if (isSame && now - state.lastClickTime <= 350) {
            state.lastClickTime = 0;
            state.lastClickCell = null;
            tryPlacePixel(pos);
        } else {
            state.lastClickTime = now;
            state.lastClickCell = pos;
        }
    });

    document.getElementById("zoom-in").addEventListener("click", () => zoomAt(state.viewW / 2, state.viewH / 2, 1.25));
    document.getElementById("zoom-out").addEventListener("click", () => zoomAt(state.viewW / 2, state.viewH / 2, 1 / 1.25));
    dom.zoomBadge.addEventListener("click", () => zoomAt(state.viewW / 2, state.viewH / 2, CELL_DEFAULT / state.cell));

    async function decompressZlib(compressedBytes) {
        const ds = new DecompressionStream("deflate");
        const writer = ds.writable.getWriter();
        writer.write(compressedBytes);
        writer.close();
        return new Uint8Array(await new Response(ds.readable).arrayBuffer());
    }

    function connectWs() {
        if (state.stopped) return;
        dom.loadingText.textContent = "Загружаем холст…";
        const ws = new WebSocket(`${wsBase.replace(/\/$/, "")}/ws/canvas?token=${encodeURIComponent(token)}`);
        ws.binaryType = "arraybuffer";
        state.ws = ws;

        ws.onopen = () => {
            state.backoff = 1000;
            showError(null);
        };

        ws.onmessage = async (event) => {
            if (event.data instanceof ArrayBuffer) {
                const view = new DataView(event.data);
                if (!view.byteLength) return;
                const opcode = view.getUint8(0);

                if (opcode === OP_BOARD_INIT) {
                    const width = view.getUint16(1, false);
                    const height = view.getUint16(3, false);
                    state.cooldownSeconds = view.getUint8(5);
                    const raw = await decompressZlib(new Uint8Array(event.data, 6));

                    if (raw.length === width * height) {
                        pendingPlacements.clear();
                        for (let i = 0; i < raw.length; i++) setPixel(i, raw[i]);
                        flushBuffer();
                        if (!state.ready) {
                            state.ready = true;
                            dom.loadingOverlay.style.display = "none";
                            if (!state.userMoved) centerBoard(state.cell);
                        }
                    }
                } else if (opcode === OP_PIXELS_BATCH) {
                    const count = view.getUint16(1, false);
                    for (let i = 0, offset = 3; i < count; i++, offset += 9) {
                        const x = view.getUint16(offset, false);
                        const y = view.getUint16(offset + 2, false);
                        const cIdx = view.getUint8(offset + 4);
                        if (x < BOARD_WIDTH && y < BOARD_HEIGHT) {
                            const pos = y * BOARD_WIDTH + x;
                            pendingPlacements.delete(pos);
                            setPixel(pos, cIdx);
                        }
                    }
                    if (count > 0) flushBuffer();
                }
                return;
            }

            try {
                const msg = JSON.parse(event.data);
                if (msg.type === "cooldown") {
                    state.cooldownDeadline = performance.now() + msg.retry_after * 1000;
                    showError(`Слишком часто: подождите ${msg.retry_after} с`);
                } else if (msg.type === "error") {
                    if (pendingPlacements.size > 0) {
                        for (const [pos, prevColor] of pendingPlacements) setPixel(pos, prevColor);
                        pendingPlacements.clear();
                        flushBuffer();
                    }
                    state.cooldownDeadline = 0;
                    showError(`Сервер: ${msg.message || "неизвестная ошибка"}`);
                }
            } catch (_) { }
        };

        ws.onclose = (e) => {
            if (state.stopped) return;
            if (e.code === 4003 || e.code === 4004) {
                window.location.href = "/";
                return;
            }
            dom.loadingText.textContent = "Нет сети, переподключение…";
            setTimeout(connectWs, state.backoff);
            state.backoff = Math.min(state.backoff * 2, 30000);
        };
    }

    connectWs();
})();