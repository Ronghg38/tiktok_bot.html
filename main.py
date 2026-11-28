import os
import re
import time
import threading
from collections import Counter
from datetime import datetime, timedelta
import pytz
import requests
from bs4 import BeautifulSoup
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.background import BackgroundScheduler

# --- CẤU HÌNH HỆ THỐNG ---
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
BOT_ID = os.environ.get("BOT_ID", "CAUTURONG BOT")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("Chưa cấu hình biến môi trường TELEGRAM_BOT_TOKEN!")

bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)
app = Flask(__name__)
VN_TZ = pytz.timezone("Asia/Ho_Chi_Minh")

# Thứ tự cố định: Miền Nam -> Miền Trung -> Miền Bắc
REGION_ORDER = ["mn", "mt", "mb"]
REGION_NAMES = {
    "mn": "Miền Nam",
    "mt": "Miền Trung",
    "mb": "Miền Bắc",
}

# --- LỊCH MỞ THƯỞNG & RSS THEO TỪNG ĐÀI ---
# weekday(): 0=Thứ 2, 1=Thứ 3, 2=Thứ 4, 3=Thứ 5, 4=Thứ 6, 5=Thứ 7, 6=Chủ Nhật
STATION_RSS = {
    # Miền Nam
    "tphcm": ("TP. Hồ Chí Minh", "https://xskt.com.vn/rss-feed/tp-hcm-xshcm.rss"),
    "dongthap": ("Đồng Tháp", "https://xskt.com.vn/rss-feed/dong-thap-xsdt.rss"),
    "camau": ("Cà Mau", "https://xskt.com.vn/rss-feed/ca-mau-xscm.rss"),
    "bentre": ("Bến Tre", "https://xskt.com.vn/rss-feed/ben-tre-xsbtr.rss"),
    "vungtau": ("Vũng Tàu", "https://xskt.com.vn/rss-feed/vung-tau-xsvt.rss"),
    "baclieu": ("Bạc Liêu", "https://xskt.com.vn/rss-feed/bac-lieu-xsbl.rss"),
    "dongnai": ("Đồng Nai", "https://xskt.com.vn/rss-feed/dong-nai-xsdn.rss"),
    "cantho": ("Cần Thơ", "https://xskt.com.vn/rss-feed/can-tho-xsct.rss"),
    "soctrang": ("Sóc Trăng", "https://xskt.com.vn/rss-feed/soc-trang-xsst.rss"),
    "tayninh": ("Tây Ninh", "https://xskt.com.vn/rss-feed/tay-ninh-xstn.rss"),
    "angiang": ("An Giang", "https://xskt.com.vn/rss-feed/an-giang-xsag.rss"),
    "binhthuan": ("Bình Thuận", "https://xskt.com.vn/rss-feed/binh-thuan-xsbth.rss"),
    "vinhlong": ("Vĩnh Long", "https://xskt.com.vn/rss-feed/vinh-long-xsvl.rss"),
    "binhduong": ("Bình Dương", "https://xskt.com.vn/rss-feed/binh-duong-xsbd.rss"),
    "travinh": ("Trà Vinh", "https://xskt.com.vn/rss-feed/tra-vinh-xstv.rss"),
    "longan": ("Long An", "https://xskt.com.vn/rss-feed/long-an-xsla.rss"),
    "binhphuoc": ("Bình Phước", "https://xskt.com.vn/rss-feed/binh-phuoc-xsbp.rss"),
    "haugiang": ("Hậu Giang", "https://xskt.com.vn/rss-feed/hau-giang-xshg.rss"),
    "tiengiang": ("Tiền Giang", "https://xskt.com.vn/rss-feed/tien-giang-xstg.rss"),
    "kiengiang": ("Kiên Giang", "https://xskt.com.vn/rss-feed/kien-giang-xskg.rss"),
    "dalat": ("Đà Lạt", "https://xskt.com.vn/rss-feed/da-lat-xsdl.rss"),
    # Miền Trung
    "thuathienhue": ("Thừa Thiên Huế", "https://xskt.com.vn/rss-feed/thua-thien-hue-xstth.rss"),
    "phuyen": ("Phú Yên", "https://xskt.com.vn/rss-feed/phu-yen-xspy.rss"),
    "daklak": ("Đắk Lắk", "https://xskt.com.vn/rss-feed/dak-lak-xsdlk.rss"),
    "quangnam": ("Quảng Nam", "https://xskt.com.vn/rss-feed/quang-nam-xsqnm.rss"),
    "danang": ("Đà Nẵng", "https://xskt.com.vn/rss-feed/da-nang-xsdng.rss"),
    "khanhhoa": ("Khánh Hòa", "https://xskt.com.vn/rss-feed/khanh-hoa-xskh.rss"),
    "binhdinh": ("Bình Định", "https://xskt.com.vn/rss-feed/binh-dinh-xsbdi.rss"),
    "quangtri": ("Quảng Trị", "https://xskt.com.vn/rss-feed/quang-tri-xsqt.rss"),
    "quangbinh": ("Quảng Bình", "https://xskt.com.vn/rss-feed/quang-binh-xsqb.rss"),
    "gialai": ("Gia Lai", "https://xskt.com.vn/rss-feed/gia-lai-xsgl.rss"),
    "ninhthuan": ("Ninh Thuận", "https://xskt.com.vn/rss-feed/ninh-thuan-xsnt.rss"),
    "quangngai": ("Quảng Ngãi", "https://xskt.com.vn/rss-feed/quang-ngai-xsqng.rss"),
    "daknong": ("Đắk Nông", "https://xskt.com.vn/rss-feed/dak-nong-xsđno.rss"),
    "kontum": ("Kon Tum", "https://xskt.com.vn/rss-feed/kon-tum-xskt.rss"),
    # Miền Bắc
    "xsmb": ("Miền Bắc", "https://xskt.com.vn/rss-feed/mien-bac-xsmb.rss"),
}

SCHEDULE_BY_WEEKDAY = {
    "mn": {
        0: ["tphcm", "dongthap", "camau"],
        1: ["bentre", "vungtau", "baclieu"],
        2: ["dongnai", "cantho", "soctrang"],
        3: ["tayninh", "angiang", "binhthuan"],
        4: ["vinhlong", "binhduong", "travinh"],
        5: ["tphcm", "longan", "binhphuoc", "haugiang"],
        6: ["tiengiang", "kiengiang", "dalat"],
    },
    "mt": {
        0: ["thuathienhue", "phuyen"],
        1: ["daklak", "quangnam"],
        2: ["danang", "khanhhoa"],
        3: ["binhdinh", "quangtri", "quangbinh"],
        4: ["gialai", "ninhthuan"],
        5: ["danang", "quangngai", "daknong"],
        6: ["thuathienhue", "khanhhoa", "kontum"],
    },
    "mb": {
        0: ["xsmb"], 1: ["xsmb"], 2: ["xsmb"], 3: ["xsmb"],
        4: ["xsmb"], 5: ["xsmb"], 6: ["xsmb"],
    },
}

WEEKDAY_NAMES = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ Nhật"]

def get_stations_for_weekday(region: str, weekday: int):
    return SCHEDULE_BY_WEEKDAY[region][weekday]

def get_next_draw_date_for_station(station_code: str, from_dt: datetime) -> datetime:
    for region in REGION_ORDER:
        for wd, codes in SCHEDULE_BY_WEEKDAY[region].items():
            if station_code in codes:
                for offset in range(1, 8):
                    candidate = from_dt + timedelta(days=offset)
                    if candidate.weekday() == wd:
                        return candidate
    return from_dt + timedelta(days=1)

# --- TIỆN ÍCH GỬI TIN NHẮN AN TOÀN GIỚI HẠN TELEGRAM ---
def send_long_message(chat_id: int | str, text: str, max_len: int = 3900):
    if len(text) <= max_len:
        bot.send_message(chat_id, text, parse_mode="Markdown")
        return

    chunks = []
    current = ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > max_len:
            if current:
                chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        chunks.append(current)

    for chunk in chunks:
        bot.send_message(chat_id, chunk, parse_mode="Markdown")
        time.sleep(0.4)

# --- BỘ LẤY DỮ LIỆU THỰC TẾ & PHÂN TÍCH ---
def parse_dd_mm(date_str: str, ref_year: int):
    m = re.match(r"^(\d{1,2})/(\d{1,2})$", date_str.strip())
    if not m:
        return None
    day, month = int(m.group(1)), int(m.group(2))
    year = ref_year
    if month == 12 and datetime.now(VN_TZ).month == 1:
        year -= 1
    try:
        return datetime(year, month, day).date()
    except ValueError:
        return None

def parse_full_prizes(desc_clean: str):
    prize_labels = ["ĐB", "1", "2", "3", "4", "5", "6", "7", "8"]
    pattern = re.compile(r"\b(ĐB|[1-8]):\s*([^|]+?)(?=(?:\s+(?:ĐB|[1-8]):)|$)")
    matches = pattern.findall(desc_clean)

    prizes_map = {}
    for label, raw_nums in matches:
        nums = re.findall(r"\d+", raw_nums)
        if nums:
            prizes_map[label] = nums

    ordered = []
    for lbl in prize_labels:
        if lbl in prizes_map:
            title_lbl = "Giải ĐB" if lbl == "ĐB" else f"Giải {lbl}"
            ordered.append((title_lbl, " - ".join(prizes_map[lbl])))

    all_nums = [n for nums in prizes_map.values() for n in nums]
    loto = [n[-2:] for n in all_nums if len(n) >= 2]
    db = prizes_map.get("ĐB", [""])[0]
    g1 = prizes_map.get("1", [""])[0]
    return db, g1, loto, ordered

def fetch_station_history(station_code: str, limit: int = 20):
    _, rss_url = STATION_RSS[station_code]
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(rss_url, headers=headers, timeout=15)
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.content, "xml")
    items = soup.find_all("item")

    ref_year = datetime.now(VN_TZ).year
    history = []
    for item in items:
        title = item.title.text.strip()
        raw_desc = BeautifulSoup(item.description.text, "html.parser").get_text(" ", strip=True)

        date_match = re.search(r"(\d{1,2}/\d{1,2})", title)
        date_str = date_match.group(1) if date_match else ""
        parsed_date = parse_dd_mm(date_str, ref_year) if date_str else None

        db, g1, loto, ordered_prizes = parse_full_prizes(raw_desc)

        if date_str and db and len(loto) >= 10:
            history.append({
                "date": date_str,
                "parsed_date": parsed_date,
                "db": db,
                "g1": g1,
                "de": db[-2:],
                "loto": loto,
                "prizes": ordered_prizes,
            })

    history.sort(key=lambda x: x["parsed_date"] or datetime.min.date(), reverse=True)
    return history[:limit]

def has_actual_result_for_date(station_code: str, target_date) -> bool:
    history = fetch_station_history(station_code, limit=3)
    return any(item["parsed_date"] == target_date for item in history)

def calc_pascal_pair(db: str, g1: str):
    digits = [int(ch) for ch in f"{db}{g1}" if ch.isdigit()]
    if len(digits) < 3:
        return None
    while len(digits) > 2:
        digits = [(digits[i] + digits[i + 1]) % 10 for i in range(len(digits) - 1)]
    pair = f"{digits[0]}{digits[1]}"
    return pair, pair[::-1]

def calc_lo_gan(history: list, top_n: int = 4):
    if not history:
        return []
    total_draws = len(history)
    last_seen_idx = {}
    for idx, rec in enumerate(history):
        for num in set(rec["loto"]):
            if num not in last_seen_idx:
                last_seen_idx[num] = idx

    gan_list = []
    for n in range(100):
        code = f"{n:02d}"
        gan_draws = last_seen_idx.get(code, total_draws)
        gan_list.append((gan_draws, code))

    gan_list.sort(key=lambda x: (-x[0], x[1]))
    return [f"`{code}` ({draws} kỳ)" for draws, code in gan_list[:top_n]]

def format_full_result_block(station_name: str, record: dict) -> str:
    prize_lines = [f"• *{lbl}:* `{vals}`" for lbl, vals in record["prizes"]]
    loto_sorted = ", ".join(sorted(record["loto"]))
    nhay = [k for k, v in Counter(record["loto"]).items() if v > 1]

    return (
        f"📋 *KẾT QUẢ THỰC TẾ {station_name.upper()} ({record['date']})*\n"
        + "\n".join(prize_lines)
        + f"\n🔢 *Lô tô ({len(record['loto'])} giải):* `{loto_sorted}`"
        + f"\n🎯 *Đề:* `{record['de']}` | *Lô nhiều nháy:* {', '.join(nhay) if nhay else 'Không có'}"
    )

def format_soicau_block(station_code: str, station_name: str, history: list, from_dt: datetime) -> str:
    if len(history) < 2:
        return f"⚠️ *{station_name}*: Chưa đủ dữ liệu lịch sử để soi cầu."

    latest = history[0]
    prev = history[1]
    next_draw_dt = get_next_draw_date_for_station(station_code, from_dt)
    next_draw_str = f"{WEEKDAY_NAMES[next_draw_dt.weekday()]}, {next_draw_dt.strftime('%d/%m/%Y')}"

    lo_roi = sorted(list(set(latest["loto"]) & set(prev["loto"])))
    freq_7d = Counter(num for day in history[:7] for num in day["loto"])
    top_3_hot = [f"`{num}` ({count} lần)" for num, count in freq_7d.most_common(3)]

    cau_db_1 = latest["db"][0] + prev["db"][-1]
    cau_db_2 = cau_db_1[::-1]
    cham_de = latest["db"][len(latest["db"]) // 2]
    btl = latest["db"][:2]

    pascal = calc_pascal_pair(latest["db"], latest["g1"])
    pascal_str = f"`{pascal[0]}` - `{pascal[1]}`" if pascal else "N/A"
    lo_gan_top = calc_lo_gan(history, top_n=4)

    return (
        f"🔮 *SOI CẦU {station_name.upper()} — KỲ TIẾP THEO ({next_draw_str})*\n"
        f"• Bạch thủ lô (đầu ĐB): `{btl}`\n"
        f"• Song thủ lô (ghép ĐB): `{cau_db_1}` - `{cau_db_2}`\n"
        f"• Cầu Pascal (ĐB + G1): {pascal_str}\n"
        f"• Chạm Đề tham khảo: *Chạm {cham_de}*\n"
        f"• Lô rơi kỳ trước: {', '.join([f'`{x}`' for x in lo_roi]) if lo_roi else 'Không có'}\n"
        f"• Top lô chạy đều (7 kỳ): {', '.join(top_3_hot)}\n"
        f"• Lô gan lâu chưa về: {', '.join(lo_gan_top)}"
    )

def build_station_full_and_soicau(station_code: str, from_dt: datetime, include_soicau: bool = True) -> str:
    station_name, _ = STATION_RSS[station_code]
    history = fetch_station_history(station_code, limit=20)
    if not history:
        return f"⚠️ Chưa lấy được kết quả thực tế cho *{station_name}*."

    result_part = format_full_result_block(station_name, history[0])
    if not include_soicau:
        return result_part

    soicau_part = format_soicau_block(station_code, station_name, history, from_dt)
    return f"{result_part}\n\n{soicau_part}"

def build_region_report(region: str, ref_dt: datetime, include_soicau: bool = True) -> str:
    stations = get_stations_for_weekday(region, ref_dt.weekday())
    blocks = [
        build_station_full_and_soicau(code, ref_dt, include_soicau=include_soicau)
        for code in stations
    ]
    title_mode = "KQ THỰC TẾ & SOI CẦU" if include_soicau else "KẾT QUẢ THỰC TẾ"
    return (
        f"🤖 *{BOT_ID} — {title_mode} {REGION_NAMES[region].upper()} ({WEEKDAY_NAMES[ref_dt.weekday()]}, {ref_dt.strftime('%d/%m')})*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        + ("\n\n" + "═" * 20 + "\n\n").join(blocks)
        + "\n━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ _Dữ liệu từ KQ thực tế, chỉ mang tính tham khảo._"
    )

# --- GIAO DIỆN CHỌN ĐÀI ---
def build_region_keyboard(mode: str):
    kb = InlineKeyboardMarkup(row_width=3)
    kb.add(
        InlineKeyboardButton("1. Miền Nam", callback_data=f"{mode}|reg|mn"),
        InlineKeyboardButton("2. Miền Trung", callback_data=f"{mode}|reg|mt"),
        InlineKeyboardButton("3. Miền Bắc", callback_data=f"{mode}|reg|mb"),
    )
    return kb

def build_stations_keyboard(mode: str, region: str, weekday: int):
    stations = get_stations_for_weekday(region, weekday)
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(STATION_RSS[code][0], callback_data=f"{mode}|st|{code}")
        for code in stations
    ]
    kb.add(*buttons)
    if len(stations) > 1:
        kb.add(InlineKeyboardButton(f"📌 Tất cả đài {REGION_NAMES[region]}", callback_data=f"{mode}|all|{region}"))
    kb.add(InlineKeyboardButton("⬅️ Đổi miền", callback_data=f"{mode}|back|0"))
    return kb

# --- LỆNH TELEGRAM ---
@bot.message_handler(commands=["start", "help"])
def send_welcome(message):
    text = (
        f"Chào mừng đến với *{BOT_ID}*!\n"
        "Luồng chuẩn: *KQ thực tế đầy đủ -> Soi cầu kỳ tiếp theo (Pascal, Lô gan)* theo thứ tự *Miền Nam -> Miền Trung -> Miền Bắc*.\n\n"
        "• `/soicau` - Chọn miền/đài xem KQ thực tế & soi cầu kỳ tới\n"
        "• `/kqxs` - Xem kết quả thực tế đầy đủ theo miền/đài\n"
        "• `/chay3mien` - Chạy tuần tự MN -> MT -> MB (KQ + Soi cầu)\n"
        "• `/lich` - Xem lịch mở thưởng các miền"
    )
    bot.reply_to(message, text, parse_mode="Markdown")

@bot.message_handler(commands=["id"])
def send_chat_id(message):
    bot.reply_to(message, f"Chat ID của bạn là: `{message.chat.id}`", parse_mode="Markdown")

@bot.message_handler(commands=["lich"])
def send_schedule(message):
    now = datetime.now(VN_TZ)
    wd = now.weekday()
    lines = [f"🗓 *LỊCH MỞ THƯỞNG ({WEEKDAY_NAMES[wd]} - {now.strftime('%d/%m')})*"]
    for reg in REGION_ORDER:
        names = ", ".join(STATION_RSS[c][0] for c in get_stations_for_weekday(reg, wd))
        lines.append(f"• *{REGION_NAMES[reg]}:* {names}")
    bot.reply_to(message, "\n".join(lines), parse_mode="Markdown")

@bot.message_handler(commands=["soicau"])
def cmd_soicau(message):
    now = datetime.now(VN_TZ)
    text = (
        f"🔮 *KQ THỰC TẾ & SOI CẦU KỲ TỚI ({WEEKDAY_NAMES[now.weekday()]}, {now.strftime('%d/%m')})*\n"
        "Chọn miền theo thứ tự *Miền Nam -> Miền Trung -> Miền Bắc*:"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=build_region_keyboard("soicau"))

@bot.message_handler(commands=["kqxs"])
def cmd_kqxs(message):
    now = datetime.now(VN_TZ)
    text = (
        f"📋 *KẾT QUẢ THỰC TẾ ĐẦY ĐỦ ({WEEKDAY_NAMES[now.weekday()]}, {now.strftime('%d/%m')})*\n"
        "Chọn miền để tra cứu:"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=build_region_keyboard("kqxs"))

@bot.message_handler(commands=["chay3mien"])
def cmd_run_all_3_regions(message):
    bot.send_message(
        message.chat.id,
        "⏳ Đang gửi KQ thực tế đầy đủ + Soi cầu (Pascal, Lô gan) tuần tự *Miền Nam -> Miền Trung -> Miền Bắc*...",
        parse_mode="Markdown",
    )
    now = datetime.now(VN_TZ)
    for reg in REGION_ORDER:
        try:
            report = build_region_report(reg, now, include_soicau=True)
            send_long_message(message.chat.id, report)
            time.sleep(1)
        except Exception as e:
            bot.send_message(message.chat.id, f"⚠️ Lỗi {REGION_NAMES[reg]}: {e}")

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    mode, action, payload = call.data.split("|", 2)
    now = datetime.now(VN_TZ)

    try:
        if action == "back":
            bot.edit_message_text(
                "Chọn miền (Miền Nam -> Miền Trung -> Miền Bắc):",
                call.message.chat.id,
                call.message.message_id,
                parse_mode="Markdown",
                reply_markup=build_region_keyboard(mode),
            )
            return

        if action == "reg":
            bot.edit_message_text(
                f"📍 *{REGION_NAMES[payload]}* — Chọn đài mở thưởng ({WEEKDAY_NAMES[now.weekday()]}):",
                call.message.chat.id,
                call.message.message_id,
                parse_mode="Markdown",
                reply_markup=build_stations_keyboard(mode, payload, now.weekday()),
            )
            return

        bot.answer_callback_query(call.id, "Đang lấy KQ thực tế...")

        if action == "st":
            content = build_station_full_and_soicau(payload, now, include_soicau=(mode == "soicau"))
            send_long_message(call.message.chat.id, content + "\n\n_Số liệu chỉ mang tính tham khảo._")

        elif action == "all":
            report = build_region_report(payload, now, include_soicau=(mode == "soicau"))
            send_long_message(call.message.chat.id, report)

    except Exception as e:
        bot.send_message(call.message.chat.id, f"⚠️ Lỗi xử lý: {e}")

# --- LUỒNG TỰ ĐỘNG THEO KẾT QUẢ THỰC TẾ: MN -> MT -> MB ---
def wait_and_send_region(region: str, max_retries: int = 6, retry_seconds: int = 120):
    if not TELEGRAM_CHAT_ID:
        return

    now = datetime.now(VN_TZ)
    today_date = now.date()
    stations = get_stations_for_weekday(region, now.weekday())
    anchor_station = stations[0]

    for attempt in range(1, max_retries + 1):
        try:
            if has_actual_result_for_date(anchor_station, today_date):
                report = build_region_report(region, now, include_soicau=True)
                send_long_message(TELEGRAM_CHAT_ID, report)
                return
        except Exception as e:
            print(f"[{REGION_NAMES[region]}] Lần thử {attempt} lỗi: {e}")

        if attempt < max_retries:
            time.sleep(retry_seconds)

    try:
        report = build_region_report(region, now, include_soicau=True)
        send_long_message(
            TELEGRAM_CHAT_ID,
            f"ℹ️ _Chưa thấy bản tin đúng ngày {today_date.strftime('%d/%m')}, gửi theo KQ thực tế gần nhất:_\n\n" + report,
        )
    except Exception as e:
        print(f"[{REGION_NAMES[region]}] Gửi dự phòng lỗi: {e}")

scheduler = BackgroundScheduler(timezone=VN_TZ)
scheduler.add_job(wait_and_send_region, "cron", args=["mn"], hour=16, minute=35)
scheduler.add_job(wait_and_send_region, "cron", args=["mt"], hour=17, minute=35)
scheduler.add_job(wait_and_send_region, "cron", args=["mb"], hour=18, minute=35)
scheduler.start()

# Khởi động luồng polling ngay khi module `app` được Gunicorn import
def _start_telegram_polling():
    bot.infinity_polling(timeout=60, long_polling_timeout=60)

threading.Thread(target=_start_telegram_polling, daemon=True).start()

@app.route("/")
def health_check():
    return f"{BOT_ID} is running!", 200
