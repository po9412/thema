"""키움 REST API 클라이언트 v2"""

import requests
from datetime import datetime, timedelta
from typing import Optional


BASE_URL = "https://api.kiwoom.com"
MOCK_URL = "https://mockapi.kiwoom.com"


class KiwoomClient:
    def __init__(self, appkey: str, secretkey: str, use_mock: bool = False):
        self.appkey    = appkey
        self.secretkey = secretkey
        self.base_url  = MOCK_URL if use_mock else BASE_URL
        self.token: Optional[str] = None
        self.token_expires: Optional[datetime] = None

    # ── 인증 ───────────────────────────────────────────────
    def get_token(self) -> str:
        if self.token and self.token_expires and datetime.now() < self.token_expires:
            return self.token
        res = requests.post(
            f"{self.base_url}/oauth2/token",
            headers={"api-id":"au10001","Content-Type":"application/json;charset=UTF-8"},
            json={"grant_type":"client_credentials","appkey":self.appkey,"secretkey":self.secretkey},
            timeout=10,
        )
        res.raise_for_status()
        data = res.json()
        if data.get("return_code") != 0:
            raise RuntimeError(f"토큰 발급 실패: {data.get('return_msg')}")
        self.token = data["token"]
        exp = data.get("expires_dt","")
        self.token_expires = (
            datetime.strptime(exp,"%Y%m%d%H%M%S") - timedelta(minutes=5)
            if exp and len(exp)==14 else datetime.now() + timedelta(hours=23)
        )
        return self.token

    def _headers(self, api_id: str) -> dict:
        return {
            "api-id": api_id,
            "authorization": f"Bearer {self.get_token()}",
            "Content-Type": "application/json;charset=UTF-8",
        }

    def _post(self, path: str, api_id: str, body: dict) -> dict:
        res = requests.post(
            f"{self.base_url}{path}",
            headers=self._headers(api_id),
            json=body, timeout=15,
        )
        res.raise_for_status()
        data = res.json()
        if data.get("return_code") not in (0, None):
            raise RuntimeError(f"API 오류 [{api_id}]: {data.get('return_msg')}")
        return data

    # ── 테마 ───────────────────────────────────────────────
    def get_theme_list(self, sort="3", date_tp="1", stex_tp="1") -> list:
        """ka90001 테마그룹별요청"""
        return self._post("/api/dostk/thme","ka90001",{
            "qry_tp":"0","stk_cd":"","date_tp":date_tp,
            "thema_nm":"","flu_pl_amt_tp":sort,"stex_tp":stex_tp,
        }).get("thema_grp",[])

    def get_theme_stocks(self, theme_code: str, date_tp="1", stex_tp="1") -> dict:
        """ka90002 테마구성종목요청"""
        return self._post("/api/dostk/thme","ka90002",{
            "date_tp":date_tp,"thema_grp_cd":theme_code,"stex_tp":stex_tp,
        })

    # ── 종목 기본정보 ─────────────────────────────────────
    def get_stock_basic(self, stk_cd: str) -> dict:
        """ka10001 주식기본정보요청"""
        return self._post("/api/dostk/stkinfo","ka10001",{"stk_cd":stk_cd})

    # ── 차트 ───────────────────────────────────────────────
    def get_minute_chart(self, stk_cd: str, tic_scope="3") -> list:
        """ka10080 주식분봉차트조회요청"""
        try:
            return self._post("/api/dostk/chart","ka10080",{
                "stk_cd":stk_cd,"tic_scope":tic_scope,"upd_stkpc_tp":"1","base_dt":"",
            }).get("stk_min_pole_chart_qry",[])
        except Exception:
            return []

    def get_daily_chart(self, stk_cd: str) -> list:
        """ka10081 주식일봉차트조회요청"""
        try:
            return self._post("/api/dostk/chart","ka10081",{
                "stk_cd":stk_cd,
                "base_dt":datetime.now().strftime("%Y%m%d"),
                "upd_stkpc_tp":"1",
            }).get("stk_dt_pole_chart_qry",[])
        except Exception:
            return []

    def get_monthly_chart(self, stk_cd: str) -> list:
        """ka10083 주식월봉차트조회요청"""
        try:
            return self._post("/api/dostk/chart","ka10083",{
                "stk_cd":stk_cd,
                "base_dt":datetime.now().strftime("%Y%m%d"),
                "upd_stkpc_tp":"1",
            }).get("stk_mth_pole_chart_qry",[])
        except Exception:
            return []

    def get_stocks_info(self, stk_cds: list) -> dict:
        """ka10095 관심종목정보요청
        stk_cds: 종목코드 리스트 (최대 50개, | 구분)
        반환: {stk_cd: {cur_prc, flu_rt, pred_pre, trde_qty, ...}}
        """
        try:
            joined = "|".join(stk_cds[:50])
            data = self._post("/api/dostk/stkinfo","ka10095",{"stk_cd": joined})
            result = {}
            for s in data.get("atn_stk_infr", []):
                cd = s.get("stk_cd","")
                if cd:
                    result[cd] = s
            return result
        except Exception:
            return {}

    def get_stock_list(self, mrkt_tp="0") -> list:
        """ka10099 종목정보 리스트
        mrkt_tp: 0=코스피, 10=코스닥
        반환: [{"code","name","marketName","upName","lastPrice",...}, ...]
        """
        try:
            data = self._post("/api/dostk/stkinfo","ka10099",{"mrkt_tp": mrkt_tp})
            return data.get("list",[])
        except Exception:
            return []

    # ── 순위 ───────────────────────────────────────────────
    def get_top_rate(self, mrkt_tp="000", stex_tp="3", sort_tp="1") -> list:
        """ka10027 전일대비등락률상위요청
        sort_tp: 1=상승률, 3=하락률
        """
        try:
            return self._post("/api/dostk/rkinfo","ka10027",{
                "mrkt_tp":mrkt_tp, "sort_tp":sort_tp,
                "trde_qty_cnd":"0000", "stk_cnd":"0",
                "crd_cnd":"0", "updown_incls":"1",
                "pric_cnd":"0", "trde_prica_cnd":"0",
                "stex_tp":stex_tp,
            }).get("pred_pre_flu_rt_upper",[])
        except Exception:
            return []

    def get_top_volume(self, mrkt_tp="000", stex_tp="3") -> list:
        """ka10030 당일거래량상위요청"""
        try:
            return self._post("/api/dostk/rkinfo","ka10030",{
                "mrkt_tp":mrkt_tp, "sort_tp":"1",
                "mang_stk_incls":"0", "crd_tp":"0",
                "trde_qty_tp":"0", "pric_tp":"0",
                "trde_prica_tp":"0", "mrkt_open_tp":"0",
                "stex_tp":stex_tp,
            }).get("tdy_trde_qty_upper",[])
        except Exception:
            return []

    def get_top_trading_value(self, mrkt_tp="000", stex_tp="3") -> list:
        """ka10032 거래대금상위요청"""
        try:
            return self._post("/api/dostk/rkinfo","ka10032",{
                "mrkt_tp":mrkt_tp, "mang_stk_incls":"0",
                "stex_tp":stex_tp,
            }).get("trde_prica_upper",[])
        except Exception:
            return []

    def get_foreign_inst_trade(self, mrkt_tp="000", stex_tp="1") -> list:
        """ka90009 외국인기관매매상위요청"""
        try:
            return self._post("/api/dostk/rkinfo","ka90009",{
                "mrkt_tp":mrkt_tp, "amt_qty_tp":"1",
                "qry_dt_tp":"1",
                "date":datetime.now().strftime("%Y%m%d"),
                "stex_tp":stex_tp,
            }).get("frgnr_orgn_trde_upper",[])
        except Exception:
            return []


# ── 유틸 (클래스 밖) ─────────────────────────────────────────────────
def flu_sig_emoji(sig: str) -> str:
    return {"1":"🔴","2":"🔺","3":"➖","4":"🔵","5":"🔻"}.get(sig,"")

def format_rate(r) -> str:
    try:
        return f"{float(r):+.2f}%"
    except Exception:
        return str(r) or "—"

def parse_price(v) -> float:
    """부호 포함 가격 문자열 → float"""
    try:
        return abs(float(str(v).replace(",","")))
    except Exception:
        return 0.0
