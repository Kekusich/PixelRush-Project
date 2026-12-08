import struct
import zlib

BOARD_WIDTH = 512
BOARD_HEIGHT = 512
BOARD_CELLS = BOARD_WIDTH * BOARD_HEIGHT

DEFAULT_COLOR_INDEX = 0
PLACE_COOLDOWN_SECONDS = 1

PALETTE = [
    "#FFFFFF",  # 0: Белый
    "#D4D7D9",  # 1: Светло-серый
    "#898D90",  # 2: Серый
    "#515252",  # 3: Темно-серый
    "#000000",  # 4: Черный
    "#BE0039",  # 5: Бордовый / малиновый
    "#FF3881",  # 6: Ярко-розовый
    "#FF99AA",  # 7: Светло-розовый
    "#FFFB00",  # 8: Желтый
    "#FFF8B8",  # 9: Кремовый / бледно-желтый
    "#94B3FF",  # 10: Светло-синий / лавандовый
    "#3690EA",  # 11: Синий
    "#51E9F4",  # 12: Голубой / циан
    "#7EED56",  # 13: Салатовый
    "#FFB470",  # 14: Персиковый / бежевый
    "#6D482F",  # 15: Коричневый
    "#6D001A",  # 16: Темно-красный
    "#FF0000",  # 17: Красный
    "#FF9100",  # 18: Оранжевый
    "#00861D",  # 19: Темно-зеленый
    "#00CC00",  # 20: Зеленый
    "#0C50CE",  # 21: Темно-синий
    "#7F189E",  # 22: Фиолетовый
    "#B44AC0",  # 23: Пурпурный / сиреневый
]

PALETTE_INDEX = {color: index for index, color in enumerate(PALETTE)}

# Бинарный протокол (Big-Endian)
OP_BOARD_INIT = 0x01
OP_PIXELS_BATCH = 0x02

BOARD_ZLIB_LEVEL = 2

# Заголовок снапшота: Opcode (B), Width (H), Height (H), Cooldown (B)
_INIT_HEADER_STRUCT = struct.Struct(">BHHB")
# Заголовок батча: Opcode (B), Count (H)
_BATCH_HEADER_STRUCT = struct.Struct(">BH")
# Один пиксель в батче: X (H), Y (H), ColorIndex (B), UserID (I)
_PIXEL_STRUCT = struct.Struct(">HHBI")


def pack_board_init(board: bytearray | bytes) -> bytes:
    header = _INIT_HEADER_STRUCT.pack(OP_BOARD_INIT, BOARD_WIDTH, BOARD_HEIGHT, PLACE_COOLDOWN_SECONDS)
    compressed = zlib.compress(bytes(board), BOARD_ZLIB_LEVEL)
    return header + compressed


def unpack_board_init(payload: bytes) -> tuple[int, int, int, bytearray]:
    opcode, width, height, cooldown = _INIT_HEADER_STRUCT.unpack_from(payload, 0)
    if opcode != OP_BOARD_INIT:
        raise ValueError("Неверный опкод для board_init")
    raw = zlib.decompress(payload[_INIT_HEADER_STRUCT.size:])
    if len(raw) != width * height:
        raise ValueError(f"Некорректный размер доски: {len(raw)}")
    return width, height, cooldown, bytearray(raw)


def pack_pixels_batch(pixels: list[tuple[int, int, int, int]]) -> bytes:
    """Упаковывает список кортежей (x, y, color_index, user_id) в сырые байты"""
    buf = bytearray(_BATCH_HEADER_STRUCT.size + len(pixels) * _PIXEL_STRUCT.size)
    _BATCH_HEADER_STRUCT.pack_into(buf, 0, OP_PIXELS_BATCH, len(pixels))
    offset = _BATCH_HEADER_STRUCT.size
    for x, y, color_idx, user_id in pixels:
        _PIXEL_STRUCT.pack_into(buf, offset, x, y, color_idx, user_id)
        offset += _PIXEL_STRUCT.size
    return bytes(buf)


def unpack_pixels_batch(payload: bytes) -> list[tuple[int, int, int, int]]:
    """Возвращает список (x, y, color_index, user_id)"""
    opcode, count = _BATCH_HEADER_STRUCT.unpack_from(payload, 0)
    if opcode != OP_PIXELS_BATCH:
        raise ValueError("Неверный опкод для pixels_batch")
    result = []
    offset = _BATCH_HEADER_STRUCT.size
    for _ in range(count):
        result.append(_PIXEL_STRUCT.unpack_from(payload, offset))
        offset += _PIXEL_STRUCT.size
    return result