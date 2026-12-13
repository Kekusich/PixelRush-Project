(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token") || sessionStorage.getItem("pr_token") || "";
    const wsBase = params.get("ws_base") || sessionStorage.getItem("pr_ws_base") || "ws://localhost:8000";
    const myUserId = Number(params.get("user_id") || sessionStorage.getItem("pr_user_id") || 0);

    if (token) sessionStorage.setItem("pr_token", token);
    if (wsBase) sessionStorage.setItem("pr_ws_base", wsBase);
    if (myUserId) sessionStorage.setItem("pr_user_id", String(myUserId));
    if (window.location.search) {
        window.history.replaceState({}, "", window.location.pathname);
    }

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

    const PALETTE_U32 = new Uint32Array(PALETTE.length);
    PALETTE.forEach((hex, idx) => {
        const r = parseInt(hex.slice(1, 3), 16);
        const g = parseInt(hex.slice(3, 5), 16);
        const b = parseInt(hex.slice(5, 7), 16);
        PALETTE_U32[idx] = (255 << 24) | (b << 16) | (g << 8) | r;
    });

    const boardIndices = new Uint8Array(BOARD_WIDTH * BOARD_HEIGHT);
    const offscreen = document.createElement("canvas");
    offscreen.width = BOARD_WIDTH;
    offscreen.height = BOARD_HEIGHT;
    const offCtx = offscreen.getContext("2d");
    const imgData = offCtx.createImageData(BOARD_WIDTH, BOARD_HEIGHT);
    const imgU32 = new Uint32Array(imgData.data.buffer);

    const viewport = document.getElementById("viewport");
    const ctx = viewport.getContext("2d", { alpha: false });

    let viewW = window.innerWidth;
    let viewH = window.innerHeight;
    let ready = false;
    let cell = CELL_DEFAULT;
    let offsetX = 0;
    let offsetY = 0;
    let userMoved = false;
    let dragging = false;
    let dragStartX = 0;
    let dragStartY = 0;
    let hoverCell = null;
    let colorIdx = 4;
    let pipette = false;
    let cooldownSeconds = 1;
    let cooldownDeadline = 0;
    const pendingPlacements = new Map();
    let lastClickTime = 0;
    let lastClickCell = null;
    let needsRedraw = true;
    let ws = null;
    let stopped = false;

    const loadingOverlay = document.getElementById("loading-overlay");
    const loadingText = document.getElementById("loading-text");
    const cooldownBadge = document.getElementById("cooldown-badge");
    const cooldownSecEl = document.getElementById("cooldown-sec");
    const zoomBadge = document.getElementById("zoom-badge");
    const errorBanner = document.getElementById("error-banner");
    const brushBtn = document.getElementById("tool-brush");
    const pipetteBtn = document.getElementById("tool-pipette");
    const paletteGrid = document.getElementById("palette-grid");

    function showError(msg) {
        if (!msg) {
            errorBanner.style.display = "none";
            return;
        }
        errorBanner.textContent = msg;
        errorBanner.style.display = "block";
    }

    function setToolPipette(enabled) {
        pipette = enabled;
        brushBtn.classList.toggle("active", !enabled);
        pipetteBtn.classList.toggle("active", enabled);
        viewport.style.cursor = enabled ? "crosshair" : "default";
    }

    function selectColor(idx) {
        colorIdx = idx;
        document.querySelectorAll(".swatch").forEach((el, i) => {
            el.classList.toggle("selected", i === idx);
        });
        setToolPipette(false);
    }

    PALETTE.forEach((hex, idx) => {
        const btn = document.createElement("div");
        btn.className = "swatch" + (idx === colorIdx ? " selected" : "");
        btn.style.backgroundColor = hex;
        btn.addEventListener("click", () => selectColor(idx));
        paletteGrid.appendChild(btn);
    });

    brushBtn.addEventListener("click", () => setToolPipette(false));
    pipetteBtn.addEventListener("click", () => setToolPipette(true));

    function goHome() {
        stopped = true;
        if (ws) ws.close();
        window.location.href = "/";
    }

    document.getElementById("home-btn").addEventListener("click", goHome);
    document.getElementById("brand-btn").addEventListener("click", goHome);

    function clamp(val, lo, hi) {
        return Math.max(lo, Math.min(hi, val));
    }

    function clampOffset(ox, oy, c) {
        const boardW = BOARD_WIDTH * c;
        const boardH = BOARD_HEIGHT * c;
        const margin = 512.0;

        return [
            clamp(ox, margin - boardW, viewW - margin),
            clamp(oy, margin - boardH, viewH - margin)
        ];
    }

    function updateView(newOx, newOy, newCell = cell) {
        cell = newCell;
        const [cx, cy] = clampOffset(newOx, newOy, cell);
        offsetX = cx;
        offsetY = cy;
        zoomBadge.textContent = `${Math.round((cell / CELL_DEFAULT) * 100)}%`;
        needsRedraw = true;
    }

    function centerBoard(c = cell) {
        updateView((viewW - BOARD_WIDTH * c) / 2, (viewH - BOARD_HEIGHT * c) / 2, c);
    }

    function zoomAt(px, py, factor) {
        userMoved = true;
        const newCell = clamp(cell * factor, CELL_MIN, CELL_MAX);
        if (newCell === cell) return;
        const ratio = newCell / cell;
        updateView(px - (px - offsetX) * ratio, py - (py - offsetY) * ratio, newCell);
    }

    function getLocalCoords(e) {
        const rect = viewport.getBoundingClientRect();
        return {
            lx: e.clientX - rect.left,
            ly: e.clientY - rect.top
        };
    }

    function screenToCell(lx, ly) {
        const drawX = Math.round(offsetX);
        const drawY = Math.round(offsetY);
        const x = Math.floor((lx - drawX) / cell);
        const y = Math.floor((ly - drawY) / cell);
        if (x >= 0 && x < BOARD_WIDTH && y >= 0 && y < BOARD_HEIGHT) {
            return { x, y };
        }
        return null;
    }

    function resizeCanvas() {
        const rect = viewport.getBoundingClientRect();
        viewW = rect.width || window.innerWidth;
        viewH = rect.height || window.innerHeight;

        const dpr = window.devicePixelRatio || 1;
        viewport.width = Math.round(viewW * dpr);
        viewport.height = Math.round(viewH * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

        if (!userMoved) {
            centerBoard(cell);
        } else {
            updateView(offsetX, offsetY, cell);
        }
        needsRedraw = true;
    }

    window.addEventListener("resize", resizeCanvas);
    resizeCanvas();

    function renderLoop() {
        const now = performance.now();
        if (cooldownDeadline > now) {
            const left = Math.ceil((cooldownDeadline - now) / 1000);
            cooldownSecEl.textContent = String(left);
            cooldownBadge.classList.add("visible");
        } else {
            cooldownBadge.classList.remove("visible");
        }

        if (needsRedraw) {
            needsRedraw = false;

            ctx.fillStyle = "#E2E5E9";
            ctx.fillRect(0, 0, viewW, viewH);

            if (ready) {
                const drawX = Math.round(offsetX);
                const drawY = Math.round(offsetY);
                const bw = BOARD_WIDTH * cell;
                const bh = BOARD_HEIGHT * cell;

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

                if (hoverCell && !dragging) {
                    const hx = drawX + hoverCell.x * cell;
                    const hy = drawY + hoverCell.y * cell;
                    const cellColorIdx = boardIndices[hoverCell.y * BOARD_WIDTH + hoverCell.x];
                    const isDarkCell = cellColorIdx === 4 || cellColorIdx === 16;

                    ctx.strokeStyle = isDarkCell
                        ? "rgba(255, 255, 255, 0.9)"
                        : "rgba(28, 25, 23, 0.75)";
                    ctx.lineWidth = 1.5;
                    ctx.strokeRect(hx + 0.5, hy + 0.5, Math.max(1, cell - 1), Math.max(1, cell - 1));
                }
            }
        }
        requestAnimationFrame(renderLoop);
    }

    requestAnimationFrame(renderLoop);

    viewport.addEventListener("wheel", (e) => {
        e.preventDefault();
        const { lx, ly } = getLocalCoords(e);
        const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
        zoomAt(lx, ly, factor);
    }, { passive: false });

    let pointerDown = false;
    let downX = 0;
    let downY = 0;

    viewport.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        pointerDown = true;
        dragging = false;
        downX = e.clientX;
        downY = e.clientY;
        dragStartX = e.clientX;
        dragStartY = e.clientY;
        viewport.setPointerCapture(e.pointerId);
    });

    viewport.addEventListener("pointermove", (e) => {
        const { lx, ly } = getLocalCoords(e);
        if (pointerDown) {
            if (!dragging) {
                if (Math.hypot(e.clientX - downX, e.clientY - downY) < 3) {
                    return;
                }
                dragging = true;
                userMoved = true;
                viewport.classList.add("grabbing");
                needsRedraw = true;
            }

            const dx = e.clientX - dragStartX;
            const dy = e.clientY - dragStartY;
            dragStartX = e.clientX;
            dragStartY = e.clientY;
            updateView(offsetX + dx, offsetY + dy, cell);
            return;
        }

        const nextHover = screenToCell(lx, ly);
        if (
            (nextHover?.x !== hoverCell?.x) ||
            (nextHover?.y !== hoverCell?.y)
        ) {
            hoverCell = nextHover;
            needsRedraw = true;
        }
    });

    function stopDrag(e) {
        if (!pointerDown && !dragging) return;
        pointerDown = false;
        const wasDragging = dragging;
        dragging = false;

        if (wasDragging) {
            viewport.classList.remove("grabbing");
        }
        if (e && viewport.hasPointerCapture(e.pointerId)) {
            viewport.releasePointerCapture(e.pointerId);
        }
        if (e) {
            const { lx, ly } = getLocalCoords(e);
            hoverCell = screenToCell(lx, ly);
        }
        needsRedraw = true;
    }

    viewport.addEventListener("pointerup", stopDrag);
    viewport.addEventListener("pointercancel", stopDrag);
    viewport.addEventListener("pointerleave", () => {
        hoverCell = null;
        needsRedraw = true;
    });

    function tryPlacePixel(pos) {
        if (!ready || pipette) return;
        if (performance.now() < cooldownDeadline) return;
        if (!ws || ws.readyState !== WebSocket.OPEN) return;

        const cellPos = pos.y * BOARD_WIDTH + pos.x;
        const prevColorIdx = boardIndices[cellPos];
        if (prevColorIdx === colorIdx) return;

        pendingPlacements.set(cellPos, prevColorIdx);
        boardIndices[cellPos] = colorIdx;
        imgU32[cellPos] = PALETTE_U32[colorIdx] || PALETTE_U32[0];
        offCtx.putImageData(imgData, 0, 0);
        needsRedraw = true;

        cooldownDeadline = performance.now() + cooldownSeconds * 1000;
        showError(null);

        ws.send(JSON.stringify({
            type: "place_pixel",
            x: pos.x,
            y: pos.y,
            color: PALETTE[colorIdx]
        }));
    }

    viewport.addEventListener("click", (e) => {
        if (!ready) return;
        const { lx, ly } = getLocalCoords(e);
        const pos = screenToCell(lx, ly);
        if (!pos) return;

        if (pipette) {
            const idx = boardIndices[pos.y * BOARD_WIDTH + pos.x];
            selectColor(idx);
            showError(null);
            return;
        }

        const now = performance.now();
        const isSameCell = lastClickCell && lastClickCell.x === pos.x && lastClickCell.y === pos.y;
        if (isSameCell && (now - lastClickTime) <= 350) {
            lastClickTime = 0;
            lastClickCell = null;
            tryPlacePixel(pos);
        } else {
            lastClickTime = now;
            lastClickCell = pos;
        }
    });

    document.getElementById("zoom-in").addEventListener("click", () => {
        zoomAt(viewW / 2, viewH / 2, 1.25);
    });
    document.getElementById("zoom-out").addEventListener("click", () => {
        zoomAt(viewW / 2, viewH / 2, 1 / 1.25);
    });
    zoomBadge.addEventListener("click", () => {
        zoomAt(viewW / 2, viewH / 2, CELL_DEFAULT / cell);
    });

    async function decompressZlib(compressedBytes) {
        const ds = new DecompressionStream("deflate");
        const writer = ds.writable.getWriter();
        writer.write(compressedBytes);
        writer.close();
        const buf = await new Response(ds.readable).arrayBuffer();
        return new Uint8Array(buf);
    }

    function rebuildOffscreenBuffer() {
        for (let i = 0; i < boardIndices.length; i++) {
            imgU32[i] = PALETTE_U32[boardIndices[i]] || PALETTE_U32[0];
        }
        offCtx.putImageData(imgData, 0, 0);
        needsRedraw = true;
    }

    let backoff = 1000;
    function connectWs() {
        if (stopped) return;
        loadingText.textContent = "Загружаем холст…";
        const url = `${wsBase.replace(/\/$/, "")}/ws/canvas?token=${encodeURIComponent(token)}`;
        ws = new WebSocket(url);
        ws.binaryType = "arraybuffer";

        ws.onopen = () => {
            backoff = 1000;
            showError(null);
        };

        ws.onmessage = async (event) => {
            if (event.data instanceof ArrayBuffer) {
                const view = new DataView(event.data);
                if (view.byteLength === 0) return;
                const opcode = view.getUint8(0);

                if (opcode === OP_BOARD_INIT) {
                    const width = view.getUint16(1, false);
                    const height = view.getUint16(3, false);
                    cooldownSeconds = view.getUint8(5);
                    const compressed = new Uint8Array(event.data, 6);
                    const raw = await decompressZlib(compressed);

                    if (raw.length === width * height) {
                        boardIndices.set(raw);
                        rebuildOffscreenBuffer();
                        if (!ready) {
                            ready = true;
                            loadingOverlay.style.display = "none";
                            if (!userMoved) centerBoard(cell);
                        }
                    }
                } else if (opcode === OP_PIXELS_BATCH) {
                    const count = view.getUint16(1, false);
                    let offset = 3;
                    let placedByMe = false;

                    for (let i = 0; i < count; i++) {
                        const x = view.getUint16(offset, false);
                        const y = view.getUint16(offset + 2, false);
                        const cIdx = view.getUint8(offset + 4);
                        const uid = view.getUint32(offset + 5, false);
                        offset += 9;

                        if (x >= 0 && x < BOARD_WIDTH && y >= 0 && y < BOARD_HEIGHT) {
                            const pos = y * BOARD_WIDTH + x;
                            pendingPlacements.delete(pos);
                            boardIndices[pos] = cIdx;
                            imgU32[pos] = PALETTE_U32[cIdx] || PALETTE_U32[0];
                        }
                        if (myUserId && uid === myUserId) {
                            placedByMe = true;
                        }
                    }

                    if (count > 0) {
                        offCtx.putImageData(imgData, 0, 0);
                        needsRedraw = true;
                    }
                    if (placedByMe) {
                        cooldownDeadline = performance.now() + cooldownSeconds * 1000;
                    }
                }
                return;
            }

            try {
                const msg = JSON.parse(event.data);
                if (msg.type === "cooldown" || msg.type === "error") {
                    if (pendingPlacements.size > 0) {
                        for (const [pos, prevColor] of pendingPlacements.entries()) {
                            boardIndices[pos] = prevColor;
                            imgU32[pos] = PALETTE_U32[prevColor] || PALETTE_U32[0];
                        }
                        pendingPlacements.clear();
                        offCtx.putImageData(imgData, 0, 0);
                        needsRedraw = true;
                    }

                    if (msg.type === "cooldown") {
                        cooldownDeadline = performance.now() + msg.retry_after * 1000;
                    } else {
                        cooldownDeadline = 0;
                        showError(`Сервер: ${msg.message || "неизвестная ошибка"}`);
                    }
                }
            } catch (_) { }
        };

        ws.onclose = (e) => {
            if (stopped) return;
            if (e.code === 4003 || e.code === 4004) {
                window.location.href = "/";
                return;
            }
            loadingText.textContent = "Нет сети, переподключение…";
            setTimeout(connectWs, backoff);
            backoff = Math.min(backoff * 2, 30000);
        };
    }

    connectWs();
})();
