import json
from datetime import datetime
import akshare as ak

# 只需在这里维护你要追踪的公开代码
STOCKS = [
    {"code": "600036", "name": "招商银行"},
    {"code": "600941", "name": "中国移动"},
    {"code": "601318", "name": "中国平安"},
]
FUNDS = [
    {"code": "019260", "name": "富国恒生港股通红利低波动ETF联接A"},
]

result = {
    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "stocks": {},
    "funds": {},
    "calendar_events": [],
}

# 1. 抓取 A 股最新价与历史分红/除权除息日
for item in STOCKS:
    code = item["code"]
    name = item["name"]
    latest_price = None
    try:
        spot = ak.stock_zh_a_spot_em()
        row = spot[spot["代码"] == code]
        if not row.empty:
            latest_price = float(row.iloc[0]["最新价"])
    except Exception as e:
        print(f"[{code}] 获取现价失败: {e}")

    div_history = []
    try:
        # 获取东方财富/同花顺历史分红配送数据
        df = ak.stock_history_dividend_detail(symbol=code, indicator="分红")
        if df is not None and not df.empty:
            df = df.head(6)  # 取最近6条记录
            for _, r in df.iterrows():
                rec = {
                    "notice_date": str(r.get("公告日期", "")),
                    "reg_date": str(r.get("股权登记日", "")),
                    "ex_date": str(r.get("除权除息日", "")),
                    "pay_date": str(r.get("派息日", r.get("红利发放日", ""))),
                    "per_10_shares": float(r.get("派息(每10股)", 0) or 0),
                    "progress": str(r.get("进度", "")),
                }
                div_history.append(rec)

                # 生成前端分红日历的三色圆点事件
                if rec["reg_date"] and rec["reg_date"] != "NaT":
                    result["calendar_events"].append({
                        "date": rec["reg_date"], "type": "reg", "code": code, "name": name,
                        "desc": f"股权登记日（每10股派{rec['per_10_shares']}元）"
                    })
                if rec["ex_date"] and rec["ex_date"] != "NaT":
                    result["calendar_events"].append({
                        "date": rec["ex_date"], "type": "ex", "code": code, "name": name,
                        "desc": f"除权除息日（每10股派{rec['per_10_shares']}元）"
                    })
                if rec["pay_date"] and rec["pay_date"] != "NaT":
                    result["calendar_events"].append({
                        "date": rec["pay_date"], "type": "pay", "code": code, "name": name,
                        "desc": f"派息日（每10股派{rec['per_10_shares']}元）"
                    })
    except Exception as e:
        print(f"[{code}] 获取分红失败: {e}")

    result["stocks"][code] = {
        "name": name,
        "latest_price": latest_price,
        "dividends": div_history,
    }

# 2. 抓取场外基金最新单位净值
for fund in FUNDS:
    code = fund["code"]
    nav = None
    nav_date = None
    try:
        df_nav = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
        if df_nav is not None and not df_nav.empty:
            last = df_nav.iloc[-1]
            nav = float(last["单位净值"])
            nav_date = str(last["净值日期"])
    except Exception as e:
        print(f"[{code}] 获取净值失败: {e}")

    result["funds"][code] = {
        "name": fund["name"],
        "nav": nav,
        "nav_date": nav_date,
    }

with open("dividend_data.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print("dividend_data.json 更新完成！")
