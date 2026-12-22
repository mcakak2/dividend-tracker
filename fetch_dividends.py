import json
import datetime
import akshare as ak
import pandas as pd

# 1. 场内 A 股股票 & ETF 列表（以后新增直接在这里加一行）
STOCKS = [
    {"code": "600036", "name": "招商银行"},
    {"code": "600941", "name": "中国移动"},
    {"code": "601318", "name": "中国平安"},
    # {"code": "515180", "name": "红利ETF易方达"},
    # {"code": "513530", "name": "港股通红利ETF"},
]

# 2. 场外基金列表（以后新增直接在这里加一行）
FUNDS = [
    {"code": "019260", "name": "富国恒生港股通红利低波ETF联接A"},
]

def safe_str(val):
    if pd.isna(val) or val is None:
        return ""
    s = str(val).strip()
    if s in ("NaT", "None", "nan", "-", ""):
        return ""
    return s[:10]

def safe_float(val):
    try:
        if pd.isna(val) or val is None:
            return 0.0
        return float(str(val).replace("元", "").strip())
    except Exception:
        return 0.0

def main():
    result = {
        "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stocks": {},
        "funds": {},
        "calendar_events": []
    }

    # ========== 一、抓取场内股票/ETF最新价与分红公告 ==========
    for item in STOCKS:
        code, name = item["code"], item["name"]
        stock_info = {"name": name, "latest_price": None}

        try:
            hist = ak.stock_zh_a_hist(symbol=code, period="daily", adjust="")
            if not hist.empty:
                stock_info["latest_price"] = round(float(hist.iloc[-1]["收盘"]), 3)
        except Exception as e:
            print(f"[{code}] 获取股价失败: {e}")

        try:
            div_df = ak.stock_fhps_detail_em(symbol=code)
            if div_df is not None and not div_df.empty:
                for _, row in div_df.tail(5).iterrows():
                    ratio_10 = safe_float(row.get("现金分红-现金分红比例"))
                    per_share = round(ratio_10 / 10.0, 6) if ratio_10 > 0 else 0.0
                    desc = f"每10股派{ratio_10}元" if ratio_10 > 0 else "分红公告"

                    date_map = [
                        ("股权登记日", "reg", "股权登记日"),
                        ("除权除息日", "ex", "除权除息日"),
                        ("派息日", "pay", "派息日"),
                    ]
                    for col, ev_type, label in date_map:
                        if col in div_df.columns:
                            d_str = safe_str(row.get(col))
                            if d_str and len(d_str) == 10 and d_str >= "2025-01-01":
                                result["calendar_events"].append({
                                    "date": d_str,
                                    "type": ev_type,
                                    "code": code,
                                    "name": name,
                                    "per_share": per_share,
                                    "desc": f"{label} · {desc}"
                                })
        except Exception as e:
            print(f"[{code}] 获取分红失败: {e}")

        result["stocks"][code] = stock_info

    # ========== 二、抓取场外基金最新净值与分红公告 ==========
    for item in FUNDS:
        code, name = item["code"], item["name"]
        fund_info = {"name": name, "nav": None}

        try:
            nav_df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
            if nav_df is not None and not nav_df.empty:
                fund_info["nav"] = round(float(nav_df.iloc[-1]["单位净值"]), 4)
        except Exception as e:
            print(f"[{code}] 获取基金净值失败: {e}")

        try:
            f_div = ak.fund_open_fund_info_em(symbol=code, indicator="分红送配详情")
            if f_div is not None and not f_div.empty:
                for _, row in f_div.tail(5).iterrows():
                    per_share = round(safe_float(row.get("每份分红")), 6)
                    desc = f"每份派{per_share}元" if per_share > 0 else "基金分红"

                    f_map = [
                        ("权益登记日", "reg", "权益登记日"),
                        ("除息日", "ex", "除息日"),
                        ("红利发放日", "pay", "红利发放日"),
                    ]
                    for col, ev_type, label in f_map:
                        if col in f_div.columns:
                            d_str = safe_str(row.get(col))
                            if d_str and len(d_str) == 10 and d_str >= "2025-01-01":
                                result["calendar_events"].append({
                                    "date": d_str,
                                    "type": ev_type,
                                    "code": code,
                                    "name": name,
                                    "per_share": per_share,
                                    "desc": f"{label} · {desc}（基金）"
                                })
        except Exception as e:
            print(f"[{code}] 获取基金分红失败: {e}")

        result["funds"][code] = fund_info

    with open("dividend_data.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"更新完成！共写入 {len(result['calendar_events'])} 条分红日历事件。")

if __name__ == "__main__":
    main()
