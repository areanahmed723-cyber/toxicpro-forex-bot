import requests
import time
import json
from datetime import datetime, timedelta
import logging
import re

# ---------- কনফিগারেশন (আপনার টোকেন ও চ্যানেল) ----------
BOT_TOKEN = "8653117476:AAEO_jnMBu4s0HqPlkfQ55Jmf46dMfehYC8"  # আপনার টোকেন
CHANNEL_ID = "@ForexPremiumSignalByToxic"  # আপনার চ্যানেল
API_URL = "http://127.0.0.1:8000/analyze"

# ফরেক্স পেয়ার লিস্ট
SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "NZDUSD", "XAUUSD"]
TIMEFRAME = "1H"
CHECK_INTERVAL = 300  # প্রতি ৫ মিনিট

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

active_trades = {}

def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHANNEL_ID, "text": text, "parse_mode": "Markdown"}
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code != 200:
            logging.error(f"Telegram Error: {r.text}")
    except Exception as e:
        logging.error(f"Send message error: {e}")

def fetch_signal(symbol):
    try:
        url = f"{API_URL}?symbol={symbol}&timeframe={TIMEFRAME}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "success":
                return data
        return None
    except Exception as e:
        logging.error(f"API Error for {symbol}: {e}")
        return None

def fetch_forex_news():
    # ডামি ফাংশন (আসল নিউজ API বসাতে পারেন)
    return []

def check_news_alerts():
    news_items = fetch_forex_news()
    if not news_items:
        return
    for news in news_items:
        msg = f"📰 *High Impact News Alert*\n━━━━━━━━━━━━━━━━\n🔹 Event: {news.get('event', 'Unknown')}\n🔹 Time: {news.get('time', 'N/A')}\n🔹 Impact: {news.get('impact', 'High')}\n\n⚠️ নিউজ চলাকালীন ট্রেডিং এড়িয়ে চলুন।"
        send_telegram_message(msg)
        break

def monitor_trades(symbol, current_price, data):
    if symbol not in active_trades:
        return False
    trade = active_trades[symbol]
    
    if trade['order_type'] == 'BUY':
        if current_price >= trade['tp']:
            profit_pips = round((current_price - trade['entry_price']) * 10000, 1)
            msg = f"✅ *TP Hit!* ({symbol})\n🔹 প্রাইস পৌঁছেছে TP: {trade['tp']:.5f}\n📈 *PROFIT: +{profit_pips} pips*"
            send_telegram_message(msg)
            del active_trades[symbol]
            return True
        elif current_price <= trade['sl']:
            loss_pips = round((trade['entry_price'] - current_price) * 10000, 1)
            msg = f"❌ *SL Hit!* ({symbol})\n🔹 প্রাইস নেমেছে SL: {trade['sl']:.5f}\n📉 *LOSS: -{loss_pips} pips*"
            send_telegram_message(msg)
            del active_trades[symbol]
            return True
        
        if not trade.get('sl_moved'):
            half_tp = trade['entry_price'] + (trade['tp'] - trade['entry_price']) * 0.5
            if current_price >= half_tp:
                trade['sl'] = trade['entry_price']
                trade['sl_moved'] = True
                msg = f"🛡️ *Safe Exit Update* ({symbol})\n🔹 SL ব্রেকইভেনে সরান: *{trade['entry_price']:.5f}*"
                send_telegram_message(msg)
        
        if trade.get('sl_moved') and not trade.get('sl_moved_second'):
            near_tp = trade['entry_price'] + (trade['tp'] - trade['entry_price']) * 0.8
            if current_price >= near_tp:
                secure_sl = trade['entry_price'] + (trade['tp'] - trade['entry_price']) * 0.3
                trade['sl'] = secure_sl
                trade['sl_moved_second'] = True
                msg = f"🛡️ *Safe Exit Update* ({symbol})\n🔹 নতুন SL: *{secure_sl:.5f}* (লাভ সুরক্ষিত)"
                send_telegram_message(msg)

    else:  # SELL
        if current_price <= trade['tp']:
            profit_pips = round((trade['entry_price'] - current_price) * 10000, 1)
            msg = f"✅ *TP Hit!* ({symbol})\n🔹 প্রাইস পৌঁছেছে TP: {trade['tp']:.5f}\n📈 *PROFIT: +{profit_pips} pips*"
            send_telegram_message(msg)
            del active_trades[symbol]
            return True
        elif current_price >= trade['sl']:
            loss_pips = round((current_price - trade['entry_price']) * 10000, 1)
            msg = f"❌ *SL Hit!* ({symbol})\n🔹 প্রাইস বেড়েছে SL: {trade['sl']:.5f}\n📉 *LOSS: -{loss_pips} pips*"
            send_telegram_message(msg)
            del active_trades[symbol]
            return True
        
        if not trade.get('sl_moved'):
            half_tp = trade['entry_price'] - (trade['entry_price'] - trade['tp']) * 0.5
            if current_price <= half_tp:
                trade['sl'] = trade['entry_price']
                trade['sl_moved'] = True
                msg = f"🛡️ *Safe Exit Update* ({symbol})\n🔹 SL ব্রেকইভেনে সরান: *{trade['entry_price']:.5f}*"
                send_telegram_message(msg)
        
        if trade.get('sl_moved') and not trade.get('sl_moved_second'):
            near_tp = trade['entry_price'] - (trade['entry_price'] - trade['tp']) * 0.8
            if current_price <= near_tp:
                secure_sl = trade['entry_price'] - (trade['entry_price'] - trade['tp']) * 0.3
                trade['sl'] = secure_sl
                trade['sl_moved_second'] = True
                msg = f"🛡️ *Safe Exit Update* ({symbol})\n🔹 নতুন SL: *{secure_sl:.5f}* (লাভ সুরক্ষিত)"
                send_telegram_message(msg)
    return False

def process_signal(data):
    symbol = data['symbol']
    confidence = data['confidence']
    if confidence < 90:
        return
    if symbol in active_trades:
        return
    
    entry = data.get('entry', 0)
    sl = data.get('sl', 0)
    tp = data.get('tp', 0)
    if entry and sl and tp:
        risk_pips = round(abs(entry - sl) * 10000, 1)
        reward_pips = round(abs(tp - entry) * 10000, 1)
        rr_ratio = round(reward_pips / risk_pips, 1) if risk_pips > 0 else 0
    else:
        risk_pips = reward_pips = rr_ratio = 0

    msg = f"📈 *TOXIC PRO - FOREX SIGNAL*\n━━━━━━━━━━━━━━━━━━━━\n"
    msg += f"🔹 *অ্যাসেট:* {symbol} ({data['timeframe']})\n"
    msg += f"🔹 *বর্তমান মূল্য:* ${data['current_price']:.5f}\n"
    msg += f"🔹 *সিগন্যাল:* {data['signal']}\n"
    msg += f"🔹 *কনফিডেন্স:* {confidence}%\n"
    msg += f"🔹 *অর্ডার টাইপ:* {data['order_type']}\n"
    msg += f"🔹 *এন্ট্রি:* {entry:.5f}\n"
    msg += f"🔹 *SL:* {sl:.5f} ({risk_pips} pips)\n"
    msg += f"🔹 *TP:* {tp:.5f} ({reward_pips} pips)\n"
    msg += f"🔹 *Risk/Reward:* 1:{rr_ratio}\n"
    msg += f"🔹 *কনফার্ম:* {data['confirmed_points']}/24\n"
    msg += f"📡 *ডাটা সোর্স:* {data.get('data_source', 'N/A')}\n"
    msg += f"━━━━━━━━━━━━━━━━━━━━\n"
    msg += f"🟢 ট্রেড মনিটরিং শুরু হয়েছে।"
    
    send_telegram_message(msg)
    
    active_trades[symbol] = {
        'entry_price': entry,
        'sl': sl,
        'tp': tp,
        'order_type': 'BUY' if 'BUY' in data['order_type'] else 'SELL',
        'sl_moved': False,
        'sl_moved_second': False,
        'open_time': datetime.now()
    }

def main():
    send_telegram_message("🤖 *TOXIC PRO FOREX BOT* চালু হয়েছে!\n\n✅ অটো সিগন্যাল মনিটরিং শুরু হচ্ছে...\n📊 মনিটরিং: " + ", ".join(SYMBOLS))
    logging.info("TOXIC PRO Forex Bot Started.")
    
    while True:
        try:
            check_news_alerts()
            for symbol in SYMBOLS:
                data = fetch_signal(symbol)
                if data and data.get('status') == 'success':
                    process_signal(data)
                    current_price = data['current_price']
                    monitor_trades(symbol, current_price, data)
            time.sleep(CHECK_INTERVAL)
        except Exception as e:
            logging.error(f"Main loop error: {e}")
            time.sleep(30)

if __name__ == "__main__":
    main()