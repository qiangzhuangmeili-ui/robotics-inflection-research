#!/usr/bin/env python3
"""Deterministic builder for the 2026-12-02 lightweight 14-company Q3 baseline."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT_DIR = pathlib.Path(__file__).resolve().parent
FIXED_NOW = os.environ.get("B20261202_FIXED_NOW", "2026-12-02T20:30:00+08:00")
PRICE_DATE = "2026-12-02"
OLD_PRICE_DATE = "2026-10-23"

INPUT_PATHS = [
    "runs/baselines/20261202_q3/q3_pdf_inventory.csv",
    "runs/baselines/20261202_q3/market_price_snapshot_20261202.json",
    "runs/issues/R04/valuation_scenarios.csv",
    "runs/issues/R04/tier3_3co/valuation_scenarios.csv",
    "runs/issues/R04/market_price_snapshot_20261023.json",
    "runs/issues/R04/tier3_3co/market_price_snapshot_20261023_t3.json",
]

# All 14 companies' verified 2026Q3 (9M) facts extracted directly from official Q3 PDFs
# and 2026H1 OCF facts from s00_v10 (for Q3 single-quarter OCF = 9M - H1 where Q3 OCF not direct).
COMPANIES_14 = [
    {
        "security_id": "SZ:002472",
        "stock_name": "双环传动",
        "pool_group": "CORE_R04",
        "shares_20260930": 849997692,
        "shares_note": "2026Q3资产负债表P7期末股本；较期初849,772,642微增+0.03%",
        "rev_9m_cny": 7118355795.66,
        "rev_9m_yoy_pct": 10.08,
        "cost_9m_cny": 5212829431.40,
        "rev_9m_prev_cny": 6466372998.15,
        "cost_9m_prev_cny": 4721498864.00,
        "np_9m_cny": 919990398.94,
        "np_9m_yoy_pct": 2.40,
        "ded_np_9m_cny": 845302202.15,
        "ded_np_9m_yoy_pct": -0.22,
        "ocf_9m_cny": 1426519812.09,
        "ocf_9m_yoy_pct": 9.91,
        "ocf_h1_cny": 1111585788.77,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 2559405730.80,
        "rev_q3_yoy_pct": 14.40,
        "np_q3_cny": 333336068.96,
        "np_q3_yoy_pct": 3.76,
        "ded_np_q3_cny": 311072439.99,
        "ded_np_q3_yoy_pct": 6.50,
        "ar_end_cny": 2941200000.19,
        "ar_beg_cny": 2758115414.50,
        "inv_end_cny": 2439452277.46,
        "inv_beg_cny": 2225853720.78,
        "cl_end_cny": 51393613.11,
        "cl_beg_cny": 35823924.93,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4-P5,P6,P7,P9",
        "q3_business_disclosure": "Q3未单列减速器分部收入(UNKNOWN)；P4-P5披露2026-09-21股东会决议终止分拆控股子公司环动科技至科创板上市并撤回申请文件；合同负债+43.46%至0.51亿，在建工程+51.59%至33.08亿",
        "health_verdict": "PASS_WITH_F2_EVENT",
        "health_detail": "Q3单季营收+14.40%、扣非同比增长+6.50%(较9M累计-0.22%显著改善)；9M OCF 14.27亿(M08=1.551)、Q3单季OCF 3.15亿保持强造血；9M毛利率26.77%(-0.21pp)稳健；仅F2须跟踪2026-09-21终止分拆环动科技后的年报单列透明度",
    },
    {
        "security_id": "SZ:300748",
        "stock_name": "金力永磁",
        "pool_group": "CORE_R04",
        "shares_20260930": 1381970097,
        "shares_note": "2026Q3资产负债表P8期末股本(A股1,140,825,581+H股241,144,516[17.45%])；期后2026-10-23注销81.36万股H股后为1,381,156,497股(-0.06%)，11月4日至12月2日累计回购未注销H股682.62万股(见12月2日翌日披露报表)",
        "rev_9m_cny": 7565850268.39,
        "rev_9m_yoy_pct": 40.81,
        "cost_9m_cny": 5933694492.91,
        "rev_9m_prev_cny": 5372948385.98,
        "cost_9m_prev_cny": 4325949694.09,
        "np_9m_cny": 760218723.05,
        "np_9m_yoy_pct": 47.48,
        "ded_np_9m_cny": 683555063.59,
        "ded_np_9m_yoy_pct": 58.93,
        "ocf_9m_cny": 1522601199.46,
        "ocf_9m_yoy_pct": None,
        "ocf_h1_cny": 1205874754.47,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 2916565803.36,
        "rev_q3_yoy_pct": 56.31,
        "np_q3_cny": 297982741.80,
        "np_q3_yoy_pct": 41.56,
        "ded_np_q3_cny": 285018044.64,
        "ded_np_q3_yoy_pct": 45.35,
        "ar_end_cny": 2782018206.07,
        "ar_beg_cny": 2470269722.35,
        "inv_end_cny": 4055020013.91,
        "inv_beg_cny": 2776975496.36,
        "cl_end_cny": 123980146.36,
        "cl_beg_cny": 85642559.19,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P1,P2,P3,P5,P6,P7,P8,P9,P10",
        "q3_business_disclosure": "P5披露9M“机器人及工业伺服电机”销售收入4.28亿元(+101.77%，占9M总营收5.66%)，具身转子模组获知名科技公司定点并按订单爬坡上量；纯具身转子金额仍UNKNOWN；含股权激励及可转债利息费用合计约1.75亿元",
        "health_verdict": "PASS_WATCH_RH02_INV",
        "health_detail": "9M营收+40.81%(Q3单季加速至+56.31%)、9M扣非+58.93%(Q3单季+45.35%)，机器人及工业伺服混合板块+101.77%；9M OCF 15.23亿(M08=2.003)大幅转佳；9M毛利率21.57%(+2.08pp)；存货较年初+46.02%至40.55亿(P2归因原材料涨价)，继续保留RH02存货观察",
    },
    {
        "security_id": "SZ:002979",
        "stock_name": "雷赛智能",
        "pool_group": "CORE_R04",
        "shares_20260930": 316001201,
        "shares_note": "2026Q3资产负债表P8期末股本316,001,201股(与R04旧基线相同)",
        "rev_9m_cny": 1908592895.71,
        "rev_9m_yoy_pct": 46.77,
        "cost_9m_cny": 1160176455.35,
        "rev_9m_prev_cny": 1300400995.73,
        "cost_9m_prev_cny": 792161972.14,
        "np_9m_cny": 299184569.06,
        "np_9m_yoy_pct": 86.80,
        "ded_np_9m_cny": 291488775.06,
        "ded_np_9m_yoy_pct": 87.81,
        "ocf_9m_cny": -51525866.57,
        "ocf_9m_yoy_pct": -127.01,
        "ocf_h1_cny": 43366289.19,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 661448176.53,
        "rev_q3_yoy_pct": 61.70,
        "np_q3_cny": 105558788.78,
        "np_q3_yoy_pct": 156.10,
        "ded_np_q3_cny": 103762202.64,
        "ded_np_q3_yoy_pct": 165.84,
        "ar_end_cny": 830164004.88,
        "ar_beg_cny": 762787169.67,
        "inv_end_cny": 623670106.67,
        "inv_beg_cny": 416487080.02,
        "cl_end_cny": 13575273.51,
        "cl_beg_cny": 12734342.60,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P1,P2,P3,P4,P6,P8,P10",
        "q3_business_disclosure": "P3-P4披露伺服系统9M营收10.08亿(+58.64%)、Q3单季3.47亿(+66.47%)，泛人形机器人部件无框电机/灵巧手/关节模组获突破但未单列金额(UNKNOWN)；9M含股份支付6,351.77万元；定增11.44亿已获证监会审核通过",
        "health_verdict": "WATCH_RH04_PERSISTS",
        "health_detail": "R04已锚定同份9M报告；Q3业绩高增但Q3单季OCF为-9,489万元、9M OCF -5,153万元(M08=-0.172)，公司解释系策略性备货(+49.7%至6.24亿)及主动减少票据贴现(应收票据+应收款项融资合计增2.81亿)；RH04仍挂钩Q4回款兑现",
    },
    {
        "security_id": "SZ:300503",
        "stock_name": "昊志机电",
        "pool_group": "CORE_R04",
        "shares_20260930": 310688746,
        "shares_note": "2026Q3资产负债表P11及首页披露最新总股本310,688,746股(含8月激励归属+246.20万股)；另9月已回购2,187,910股存放回购专户未注销",
        "rev_9m_cny": 1839393027.90,
        "rev_9m_yoy_pct": 60.90,
        "cost_9m_cny": 1054611115.63,
        "rev_9m_prev_cny": 1143200539.32,
        "cost_9m_prev_cny": 714967678.30,
        "np_9m_cny": 373990568.39,
        "np_9m_yoy_pct": 207.62,
        "ded_np_9m_cny": 354977258.66,
        "ded_np_9m_yoy_pct": 265.69,
        "ocf_9m_cny": 72026330.41,
        "ocf_9m_yoy_pct": 82.61,
        "ocf_h1_cny": 51623946.38,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 673044558.63,
        "rev_q3_yoy_pct": 52.97,
        "np_q3_cny": 141647725.39,
        "np_q3_yoy_pct": 143.40,
        "ded_np_q3_cny": 137946484.60,
        "ded_np_q3_yoy_pct": 160.99,
        "ar_end_cny": 1161291101.32,
        "ar_beg_cny": 775548827.77,
        "inv_end_cny": 783613578.30,
        "inv_beg_cny": 559023400.16,
        "cl_end_cny": 16194849.05,
        "cl_beg_cny": 12839207.13,
        "pure_robot_rev_9m": 25386000.00,
        "key_page_refs": "P2,P3,P4,P7,P10,P11,P12,P14",
        "q3_business_disclosure": "P7首次披露9M板块拆分：主轴12.82亿(+69.10%，占69.69%)、转台/直线电机2.35亿(+93.60%)、机器人核心功能部件2,538.60万元(+152.82%，占1.38%)、丝杆导轨6,461.61万(+74.70%)、Infranor运控2.08亿(+3.40%)",
        "health_verdict": "WATCH_RH04_WORSENED",
        "health_detail": "盈利超预期且P7新增披露机器人核心功能部件9M 2,539万元(+152.82%，占比1.38%)；但Q3单季OCF仅+2,040万元(单季OCF/净利0.144)，9M M08由H1的0.222进一步走低至0.193，应收账款+49.74%至11.61亿，RH04回款剪刀差未改善",
    },
    {
        "security_id": "SZ:301510",
        "stock_name": "固高科技",
        "pool_group": "CORE_R04",
        "shares_20260930": 404422880,
        "shares_note": "2026Q3资产负债表P8期末股本404,422,880股(含期权行权+441.29万股)",
        "rev_9m_cny": 644811498.17,
        "rev_9m_yoy_pct": 72.73,
        "cost_9m_cny": 318258877.98,
        "rev_9m_prev_cny": 373298546.15,
        "cost_9m_prev_cny": 192745634.64,
        "np_9m_cny": 150443312.42,
        "np_9m_yoy_pct": 237.19,
        "ded_np_9m_cny": 140452485.84,
        "ded_np_9m_yoy_pct": 255.90,
        "ocf_9m_cny": 9052529.35,
        "ocf_9m_yoy_pct": -31.13,
        "ocf_h1_cny": -824116.02,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 254076878.83,
        "rev_q3_yoy_pct": 97.36,
        "np_q3_cny": 66705726.73,
        "np_q3_yoy_pct": 386.39,
        "ded_np_q3_cny": 63938176.24,
        "ded_np_q3_yoy_pct": 454.70,
        "ar_end_cny": 375039982.64,
        "ar_beg_cny": 256338539.64,
        "inv_end_cny": 264973615.40,
        "inv_beg_cny": 145232142.12,
        "cl_end_cny": 10078248.56,
        "cl_beg_cny": 7073114.27,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4,P7,P8,P9,P10,P11",
        "q3_business_disclosure": "Q3未拆分下游行业收入，纯机器人下游仍UNKNOWN；9M综合毛利率50.64%(+2.27pp)；少数股东损益-140万(P3注并表非全资子公司亏损增加)；联营企业投资收益-567.33万",
        "health_verdict": "WATCH_RH04_PERSISTS",
        "health_detail": "Q3营收+97.36%、扣非+454.70%继续提速，毛利率升至50.64%未触发F2；Q3单季OCF+987.66万元带动9M OCF由负转正至905万元，但9M M08仅0.060(仍远低于0.5)，应收+46.31%至3.75亿、存货+82.45%至2.65亿，RH04回款压力仍在",
    },
    {
        "security_id": "SZ:300607",
        "stock_name": "拓斯达",
        "pool_group": "CORE_R04",
        "shares_20260930": 476972412,
        "shares_note": "2026Q3资产负债表P10期末股本476,972,412股(未变化)",
        "rev_9m_cny": 1969135682.11,
        "rev_9m_yoy_pct": 16.68,
        "cost_9m_cny": 1350317970.04,
        "rev_9m_prev_cny": 1687686082.11,
        "cost_9m_prev_cny": 1209397843.61,
        "np_9m_cny": 146225940.33,
        "np_9m_yoy_pct": 196.38,
        "ded_np_9m_cny": 117303582.92,
        "ded_np_9m_yoy_pct": 227.60,
        "ocf_9m_cny": 352363588.13,
        "ocf_9m_yoy_pct": 88.90,
        "ocf_h1_cny": 146918388.43,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 680891786.01,
        "rev_q3_yoy_pct": 13.18,
        "np_q3_cny": 41931484.36,
        "np_q3_yoy_pct": 103.51,
        "ded_np_q3_cny": 30612378.07,
        "ded_np_q3_yoy_pct": 99.06,
        "ar_end_cny": 950167273.27,
        "ar_beg_cny": 1027750270.77,
        "inv_end_cny": 819782912.11,
        "inv_beg_cny": 918209093.18,
        "cl_end_cny": 392258190.38,
        "cl_beg_cny": 556338766.06,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4,P6,P7,P8,P9,P10,P11",
        "q3_business_disclosure": "P6-P7披露9M工业机器人及自动化应用系统营收10.28亿(+88.83%，毛利率31.97%[-4.70pp])，自产多关节机器人收入+33.25%/签单+34.44%，但纯本体金额仍未单列(UNKNOWN)；数控机床因人形机器人零件加工需求增+50.39%；正推进H股上市及参股来勒光电49%",
        "health_verdict": "PASS_NO_FALSIFIER",
        "health_detail": "3条证伪红线均未触发：自动化板块毛利率31.97%(>28%红线)、自产多关节+33.25%、9M OCF 3.52亿(Q3单季+2.05亿，M08=2.410)；合同资产-42.40%且应收账款下降；唯当前股价对应基准2026E扣非PE升至97.5×，高倍数消化压力大",
    },
    {
        "security_id": "BJ:920593",
        "stock_name": "鼎智科技",
        "pool_group": "CORE_R04",
        "shares_20260930": 190245872,
        "shares_note": "2026Q3合并资产负债表P14期末股本190,245,872股(P16母公司表同；回购70万股库存股未注销)",
        "rev_9m_cny": 335285525.82,
        "rev_9m_yoy_pct": 74.67,
        "cost_9m_cny": 189470808.76,
        "rev_9m_prev_cny": 191952008.67,
        "cost_9m_prev_cny": 94864911.72,
        "np_9m_cny": 33183509.44,
        "np_9m_yoy_pct": 26.23,
        "ded_np_9m_cny": 32537125.51,
        "ded_np_9m_yoy_pct": 35.47,
        "ocf_9m_cny": 50397893.71,
        "ocf_9m_yoy_pct": 93.17,
        "ocf_h1_cny": 50987725.86,
        "q3_ocf_direct_cny": -589832.15,
        "rev_q3_cny": 138973987.80,
        "rev_q3_yoy_pct": 103.12,
        "np_q3_cny": 15445105.28,
        "np_q3_yoy_pct": 148.30,
        "ded_np_q3_cny": 16557621.31,
        "ded_np_q3_yoy_pct": 222.26,
        "ar_end_cny": 82191638.19,
        "ar_beg_cny": 59812456.41,
        "inv_end_cny": 93409739.32,
        "inv_beg_cny": 63271327.32,
        "cl_end_cny": 12127794.29,
        "cl_beg_cny": 5963970.71,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P3,P4,P5,P6,P12,P14,P16,P19",
        "q3_business_disclosure": "Q3未拆分纯机器人收入(UNKNOWN)；P4明确指出9M营收+74.67%/成本+99.73%主因新增东莞赛仑特并表(2025-12起并表，Q3尚未满周年)及工控/医疗需求；合同负债+103.35%至1,213万；期后11月4日及11月25日公告实控人苏达、公司及前董事长华荣伟因涉嫌信披/减持违法违规被证监会立案(2026-100/2026-104)",
        "health_verdict": "ALERT_CONSOLIDATION_AND_CSRC_CASE",
        "health_detail": "Q3营收1.39亿(+103.12%)、扣非1,656万(+222.26%)环比提速，但9M综合毛利率43.49%较上年50.58%降7.09pp(并表低毛利赛仑特稀释)，Q3单季OCF微负(-59万，9M M08=1.519)，且期后2026年11月连续披露实控人/前董事长及公司被证监会立案告知书，叠加12月2日股价较10月23日回撤33.77%",
    },
    {
        "security_id": "SZ:300433",
        "stock_name": "蓝思科技",
        "pool_group": "DEFER_R01",
        "shares_20260930": 5278740870,
        "shares_note": "2026Q3资产负债表P10期末股本5,278,740,870股(A+H总股本)",
        "rev_9m_cny": 47901825645.61,
        "rev_9m_yoy_pct": -10.74,
        "cost_9m_cny": 39965985843.63,
        "rev_9m_prev_cny": 53662536194.66,
        "cost_9m_prev_cny": 45024189218.30,
        "np_9m_cny": 1419771874.61,
        "np_9m_yoy_pct": -50.06,
        "ded_np_9m_cny": 998094761.82,
        "ded_np_9m_yoy_pct": -63.07,
        "ocf_9m_cny": 4712973676.67,
        "ocf_9m_yoy_pct": -19.35,
        "ocf_h1_cny": 2011231499.32,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 19035440030.74,
        "rev_q3_yoy_pct": -8.05,
        "np_q3_cny": 842959201.61,
        "np_q3_yoy_pct": -50.42,
        "ded_np_q3_cny": 720319056.13,
        "ded_np_q3_yoy_pct": -59.13,
        "ar_end_cny": 10982397680.32,
        "ar_beg_cny": 10775599938.42,
        "inv_end_cny": 9360075463.55,
        "inv_beg_cny": 6932310559.99,
        "cl_end_cny": 38387119.21,
        "cl_beg_cny": 29505771.39,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P1,P2,P3,P4,P8,P9,P10",
        "q3_business_disclosure": "Q3未披露机器人业务或长沙机器人子公司数据，集团合并纯机器人收入仍UNKNOWN；9M非经常性损益4.22亿(占归母29.7%)含协议赔款及政府补助",
        "health_verdict": "DEFER_NOT_TRIGGERED",
        "health_detail": "未触发重启条件：9M营收-10.74%、扣非9.98亿同比-63.07%(Q3单季扣非仍-59.13%)，未单列合并纯机器人收入与毛利率，RH06非经常性占比仍达29.7%，维持R01暂缓观察",
    },
    {
        "security_id": "SZ:002747",
        "stock_name": "埃斯顿",
        "pool_group": "HOLD_R03",
        "shares_20260930": 968666053,
        "shares_note": "2026Q3资产负债表P9期末股本968,666,053股(较期初+11.21%，主因发行H股及期权行权)",
        "rev_9m_cny": 3699111280.66,
        "rev_9m_yoy_pct": -2.96,
        "cost_9m_cny": 2501898947.15,
        "rev_9m_prev_cny": 3812024132.30,
        "cost_9m_prev_cny": 2724248238.48,
        "np_9m_cny": 170760651.53,
        "np_9m_yoy_pct": 1984.24,
        "ded_np_9m_cny": 116044256.62,
        "ded_np_9m_yoy_pct": 5537.40,
        "ocf_9m_cny": 202222904.89,
        "ocf_9m_yoy_pct": -17.14,
        "ocf_h1_cny": 44527240.04,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 1101476650.10,
        "rev_q3_yoy_pct": -12.43,
        "np_q3_cny": 18716964.18,
        "np_q3_yoy_pct": 21.54,
        "ded_np_q3_cny": 45872593.73,
        "ded_np_q3_yoy_pct": 133.31,
        "ar_end_cny": 2108720459.48,
        "ar_beg_cny": 1919235065.08,
        "inv_end_cny": 1425893165.93,
        "inv_beg_cny": 1490109178.72,
        "cl_end_cny": 478911574.01,
        "cl_beg_cny": 586558808.63,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4,P6,P7,P8,P9,P10,P12",
        "q3_business_disclosure": "P6披露现金4.871亿完成收购埃斯顿酷卓100%股权并纳入合并报表(同一控制下重述上年同期)；9M非经常性5,472万(占归母32.0%)含参股南京工艺换股公允价值收益7,717万；Q3未拆酷卓损益及工业机器人分部毛利率",
        "health_verdict": "HOLD_NOT_TRIGGERED",
        "health_detail": "虽9M扣非1.16亿、9M OCF 2.02亿(M08=1.184)改善且完成酷卓并表，但Q3单季营收同比-12.43%、合同负债较年初-18.35%(5.87亿->4.79亿)仍在收缩，应收+9.87%至21.09亿且酷卓独立损益与分部毛利率未披露，未达年报全面解除红线",
    },
    {
        "security_id": "SH:688003",
        "stock_name": "天准科技",
        "pool_group": "HOLD_R03",
        "shares_20260930": 194782352,
        "shares_note": "2026Q3资产负债表P9期末股本194,782,352股(期初194,320,500股)",
        "rev_9m_cny": 1485588803.39,
        "rev_9m_yoy_pct": 52.07,
        "cost_9m_cny": 952499597.03,
        "rev_9m_prev_cny": 976942418.55,
        "cost_9m_prev_cny": 629025971.36,
        "np_9m_cny": 66455983.04,
        "np_9m_yoy_pct": None,
        "ded_np_9m_cny": 21473628.37,
        "ded_np_9m_yoy_pct": None,
        "ocf_9m_cny": 96986267.30,
        "ocf_9m_yoy_pct": 209.89,
        "ocf_h1_cny": 81069504.98,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 598447085.00,
        "rev_q3_yoy_pct": 57.46,
        "np_q3_cny": -32026569.21,
        "np_q3_yoy_pct": None,
        "ded_np_q3_cny": 11131362.02,
        "ded_np_q3_yoy_pct": None,
        "ar_end_cny": 506879009.45,
        "ar_beg_cny": 705910135.06,
        "inv_end_cny": 2083130975.29,
        "inv_beg_cny": 1190264766.51,
        "cl_end_cny": 738662433.11,
        "cl_beg_cny": 274824605.21,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P1,P2,P3,P7,P8,P9,P10,P11,P13",
        "q3_business_disclosure": "P7披露9M新签订单35.01亿元(含税金额，+81.46%)、在手订单30.35亿元(+72.89%)，合同负债大增168.78%至7.39亿；但Q3未披露天准星智现金流/损益及具身方案毛利率(UNKNOWN)；Q3归母亏损主因持仓股票公允价值变动损益-4,489万",
        "health_verdict": "HOLD_WATCH_ORDERS_VS_INV",
        "health_detail": "订单(含税35.01亿/+81.46%)、合同负债(7.39亿/+168.8%)与9M OCF(+9,699万/+209.89%)积极，但存货较年初+75.01%至20.83亿(RH02存货扩张未消)、RH06(9M非经常性4,498万占归母67.7%)及天准星智/具身毛利率仍需2026年报验证，维持HOLD高优跟踪",
    },
    {
        "security_id": "SZ:002997",
        "stock_name": "瑞鹄模具",
        "pool_group": "HOLD_R03",
        "shares_20260930": 209321325,
        "shares_note": "2026Q3资产负债表P8期末股本209,321,325股(另发行瑞鹄转02于2026-10-15上市，暂未转股)",
        "rev_9m_cny": 2903483623.67,
        "rev_9m_yoy_pct": 11.48,
        "cost_9m_cny": 2207775336.05,
        "rev_9m_prev_cny": 2604433466.48,
        "cost_9m_prev_cny": 1931683473.43,
        "np_9m_cny": 345626315.17,
        "np_9m_yoy_pct": -2.63,
        "ded_np_9m_cny": 325444262.93,
        "ded_np_9m_yoy_pct": -4.80,
        "ocf_9m_cny": 325636445.78,
        "ocf_9m_yoy_pct": 6.32,
        "ocf_h1_cny": 141723882.02,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 1036470823.36,
        "rev_q3_yoy_pct": 10.02,
        "np_q3_cny": 104705588.74,
        "np_q3_yoy_pct": -18.19,
        "ded_np_q3_cny": 98970360.66,
        "ded_np_q3_yoy_pct": -20.94,
        "ar_end_cny": 898418014.20,
        "ar_beg_cny": 622851065.70,
        "inv_end_cny": 2481703394.54,
        "inv_beg_cny": 2430370653.14,
        "cl_end_cny": 1829641736.19,
        "cl_beg_cny": 1863813285.91,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4,P6,P7,P8,P9",
        "q3_business_disclosure": "Q3未单列机器人系统集成/AGV/AMR收入及汽车零部件毛利率(UNKNOWN)；P4披露9M资产减值损失-2,421万元(同比+8998%，计提存货跌价准备增加)；应收账款+44.24%至8.98亿",
        "health_verdict": "HOLD_NOT_TRIGGERED",
        "health_detail": "未触发重启条件：Q3单季扣非同比-20.94%(9M -4.80%)且资产减值-2,421万大幅扩大，综合毛利率23.96%(-1.87pp)，仍未单列机器人集成/AGV金额，维持HOLD",
    },
    {
        "security_id": "BJ:920570",
        "stock_name": "坤博精工",
        "pool_group": "HOLD_R00_HIGH",
        "shares_20260930": 50169821,
        "shares_note": "2026Q3资产负债表P14期末股本50,169,821股(未变化)",
        "rev_9m_cny": 118410901.47,
        "rev_9m_yoy_pct": 30.89,
        "cost_9m_cny": 88829375.04,
        "rev_9m_prev_cny": 90466382.65,
        "cost_9m_prev_cny": 70662922.26,
        "np_9m_cny": 13249385.58,
        "np_9m_yoy_pct": 192.18,
        "ded_np_9m_cny": 12529095.57,
        "ded_np_9m_yoy_pct": 236.95,
        "ocf_9m_cny": 30955615.92,
        "ocf_9m_yoy_pct": -2.09,
        "ocf_h1_cny": 18895274.94,
        "q3_ocf_direct_cny": 12060340.98,
        "rev_q3_cny": 46308329.34,
        "rev_q3_yoy_pct": 54.14,
        "np_q3_cny": 3481880.11,
        "np_q3_yoy_pct": 110.32,
        "ded_np_q3_cny": 3438421.93,
        "ded_np_q3_yoy_pct": 154.00,
        "ar_end_cny": 58240948.51,
        "ar_beg_cny": 43101440.85,
        "inv_end_cny": 32984896.91,
        "inv_beg_cny": 22240716.46,
        "cl_end_cny": 27329.73,
        "cl_beg_cny": 330109.87,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P3,P4,P6,P10,P12,P14,P17",
        "q3_business_disclosure": "P4披露营收增长系工业自动化装备零部件与半导体装备零部件订单增加；未单列机器人部件金额及毛利率(UNKNOWN)",
        "health_verdict": "HOLD_NOT_TRIGGERED",
        "health_detail": "业绩复苏(9M营收+30.89%、扣非+236.95%、M08=2.336)且毛利率升至24.98%(+3.09pp)，但Q3未首次单列机器人部件营收与毛利率，未触发R01提拔条件",
    },
    {
        "security_id": "SZ:301160",
        "stock_name": "翔楼新材",
        "pool_group": "HOLD_R00_HIGH",
        "shares_20260930": 166716915,
        "shares_note": "2026Q3资产负债表P9期末股本166,716,915股(含6月转增后164,655,936及7月定增+2,060,979股)",
        "rev_9m_cny": 1132491396.11,
        "rev_9m_yoy_pct": 2.49,
        "cost_9m_cny": 888671712.03,
        "rev_9m_prev_cny": 1105003776.45,
        "cost_9m_prev_cny": 832951310.22,
        "np_9m_cny": 129170266.50,
        "np_9m_yoy_pct": -14.73,
        "ded_np_9m_cny": 127355603.24,
        "ded_np_9m_yoy_pct": -15.00,
        "ocf_9m_cny": 237952979.11,
        "ocf_9m_yoy_pct": 249.84,
        "ocf_h1_cny": 148043242.83,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 390416992.43,
        "rev_q3_yoy_pct": -5.16,
        "np_q3_cny": 37707791.00,
        "np_q3_yoy_pct": -23.94,
        "ded_np_q3_cny": 36918976.78,
        "ded_np_q3_yoy_pct": -24.54,
        "ar_end_cny": 407573056.94,
        "ar_beg_cny": 418979969.12,
        "inv_end_cny": 385368458.93,
        "inv_beg_cny": 382413586.45,
        "cl_end_cny": 15577453.04,
        "cl_beg_cny": 4254639.71,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4,P5,P7,P8,P9",
        "q3_business_disclosure": "Q3无机器人相关分部收入披露(UNKNOWN)；2026年1月收购苏州远昌51.02%股权带来合同负债增至1,558万",
        "health_verdict": "HOLD_NOT_TRIGGERED",
        "health_detail": "Q3单季营收-5.16%、扣非-24.54%走弱，9M毛利率21.53%(-3.09pp)，且未单列机器人材料/部件营收及毛利率，未触发R01提拔条件",
    },
    {
        "security_id": "SZ:300918",
        "stock_name": "南山智尚",
        "pool_group": "HOLD_R00_HIGH",
        "shares_20260930": 506134427,
        "shares_note": "2026Q3资产负债表P7期末股本506,134,427股(未变化)",
        "rev_9m_cny": 1785295468.96,
        "rev_9m_yoy_pct": 45.65,
        "cost_9m_cny": 1378541600.59,
        "rev_9m_prev_cny": 1225773916.58,
        "cost_9m_prev_cny": 849985515.95,
        "np_9m_cny": 98605731.69,
        "np_9m_yoy_pct": -15.97,
        "ded_np_9m_cny": 93355688.22,
        "ded_np_9m_yoy_pct": -18.43,
        "ocf_9m_cny": 163834382.16,
        "ocf_9m_yoy_pct": 191.91,
        "ocf_h1_cny": 143486010.68,
        "q3_ocf_direct_cny": None,
        "rev_q3_cny": 604020718.98,
        "rev_q3_yoy_pct": 22.19,
        "np_q3_cny": 26642703.31,
        "np_q3_yoy_pct": -36.86,
        "ded_np_q3_cny": 25183212.93,
        "ded_np_q3_yoy_pct": -37.93,
        "ar_end_cny": 415750502.23,
        "ar_beg_cny": 301240283.24,
        "inv_end_cny": 1044347512.67,
        "inv_beg_cny": 905269957.23,
        "cl_end_cny": 45377959.06,
        "cl_beg_cny": 78811364.63,
        "pure_robot_rev_9m": "UNKNOWN",
        "key_page_refs": "P2,P3,P4,P5,P6,P7,P8,P9",
        "q3_business_disclosure": "Q3未披露机器人腱绳/皮肤衣金额(UNKNOWN)；P3归因营收+45.65%主因锦纶项目全线投产；资产减值损失-5,337万",
        "health_verdict": "HOLD_NOT_TRIGGERED",
        "health_detail": "虽9M OCF转正至1.64亿(+191.91%)、营收+45.65%，但受锦纶投产折旧与减值影响，9M毛利率降至22.78%(-7.88pp)、Q3单季扣非-37.93%，且未单列机器人腱绳/皮肤衣收入金额，未触发R01提拔条件",
    },
]

# 2026-12-02 scenarios for the 7 Core R04 companies
# Transparently marked UNCHANGED vs RECALIBRATED_ON_9M_FACT
CORE7_SCENARIOS = {
    "SZ:002472": {
        "calibration_status": "UNCHANGED_ON_TRACK",
        "valuation_scope_basis": "集团总量及“减速器及其他”混合分部敏感性口径(Q3未单列纯机器人收入，纯RV/环动单体仍UNKNOWN；2026-09-21已终止环动科技科创板分拆)",
        "scenarios": [
            ("BEAR", 9300000000.0, 1100000000.0, "沿用R04悲观情景：9M扣非8.45亿(-0.22%)完成76.9%，假设Q4汽车齿轮承压致全年扣非11.00亿。", "9M OCF 14.27亿(M08=1.551)现金流安全垫厚。"),
            ("BASE", 9850000000.0, 1230000000.0, "沿用R04基准情景：9M营收71.18亿/扣非8.45亿分别完成72.3%/68.7%，Q3单季扣非同比增长+6.50%，维持全年扣非12.30亿。", "现金流持续高于净利；继续跟踪存货(24.39亿)及环动终止分拆后年报披露。"),
            ("BULL", 10500000000.0, 1380000000.0, "沿用R04乐观情景：假设Q4齿轮与减速器交付加速，全年扣非13.80亿。", "估值锚仍由占约九成齿轮主业主导。"),
        ],
    },
    "SZ:300748": {
        "calibration_status": "RECALIBRATED_ON_9M_FACT",
        "valuation_scope_basis": "集团稀土永磁总量口径(9M机器人及工业伺服电机4.28亿/+101.77%占5.66%，纯具身转子UNKNOWN，保留RH02存货观察；统一A股口径=A股收盘价×2026-09-30总股本1,381,970,097股，显式披露A+H折价及期后回购注销)",
        "scenarios": [
            ("BEAR", 9800000000.0, 850000000.0, "上修自旧6.80亿(9M扣非已达6.84亿)：假设Q4稀土价格波动致单季扣非由Q3的2.85亿回落至约1.66亿，全年扣非8.50亿。", "9M OCF 15.23亿(M08=2.003)显著优于H1；但存货+46.02%至40.55亿，保留RH02警示。"),
            ("BASE", 10500000000.0, 940000000.0, "上修自旧8.20亿：9M扣非6.84亿已超旧基准83%，假设Q4扣非约2.56亿(略低于Q3的2.85亿)，全年营收105亿、扣非9.40亿。", "A+H折价注记：12-02 H股13.31港元×0.85575=11.39元，较A股25.30元折价54.98%，分市场合计市值316.10亿较全A口径349.64亿低9.59%。"),
            ("BULL", 11200000000.0, 1030000000.0, "上修自旧9.80亿：假设Q4延续Q3高景气及伺服/具身转子爬坡，Q4扣非约3.46亿，全年扣非10.30亿。", "30×PE对应扣非11.65亿；纯具身转子放量节奏待年报进一步验证。"),
        ],
    },
    "SZ:002979": {
        "calibration_status": "UNCHANGED_SAME_9M_ANCHOR",
        "valuation_scope_basis": "RH04硬约束下的集团总量(9M 19.09亿)与伺服混合分部(9M 10.08亿)口径；纯机器人收入UNKNOWN，严禁用“100万台订单”折算收入、严禁假设M08>=1.0",
        "scenarios": [
            ("BEAR", 2450000000.0, 340000000.0, "沿用R04(同9M锚定)：假设Q4通用工控与伺服放缓且票据/存货减值增加，全年扣非3.40亿。", "RH04核心警报：9M OCF=-5,153万(Q3单季-9,489万)，若Q4未回补则FCF不成立。"),
            ("BASE", 2600000000.0, 390000000.0, "沿用R04(同9M锚定)：假设Q4扣非约0.99亿，全年营收26.0亿、扣非3.90亿(9M已完成74.7%)。", "基准情景强制扣减票据与存货(+49.7%至6.24亿)占款，假设全年M08仅修复至0.3-0.6。"),
            ("BULL", 2750000000.0, 430000000.0, "沿用R04(同9M锚定)：假设Q4伺服高景气延续，全年扣非4.30亿。", "即使乐观情景PE仍约37.4×，且以Q4现金流转正(全年M08>=0.5)为前提。"),
        ],
    },
    "SZ:300503": {
        "calibration_status": "RECALIBRATED_ON_9M_FACT",
        "valuation_scope_basis": "RH04持续触发且M08降至0.193下的集团总量口径(主轴占9M 69.69%，机器人核心功能部件9M首次单列2,538.60万/+152.82%仅占1.38%；严禁因1.38%小体量给予高纯度溢价或高现金流假设)",
        "scenarios": [
            ("BEAR", 2350000000.0, 440000000.0, "上修自旧3.20亿(9M扣非已达3.55亿)：假设Q4 PCB/3C主轴季节性回落，Q4扣非降至约0.85亿，全年扣非4.40亿。", "RH04恶化警报：Q3单季OCF仅2,040万(M08由H1 0.222降至9M 0.193)，应收+49.7%至11.61亿，现金流严重滞后。"),
            ("BASE", 2500000000.0, 480000000.0, "上修自旧4.20亿：假设Q4扣非约1.25亿(略低于Q3的1.38亿)，全年营收25.0亿(+56.8%)、扣非4.80亿。", "基准情景显式纳入应收与存货(7.84亿)占款压力，仍严禁假设全年M08>=1.0。"),
            ("BULL", 2680000000.0, 520000000.0, "上修自旧5.00亿：假设Q4延续Q3高稼动率且Infranor减亏，Q4扣非约1.65亿，全年扣非5.20亿。", "30×PE对应扣非6.27亿；仍须以2026全年M08>=0.5及坏账可控为前置条件。"),
        ],
    },
    "SZ:301510": {
        "calibration_status": "RECALIBRATED_ON_9M_FACT",
        "valuation_scope_basis": "RH04持续触发(9M OCF仅905万、M08=0.060)下的集团通用运控总量口径(纯机器人下游仍UNKNOWN；严禁给予纯机器人溢价或高现金转化率假设)",
        "scenarios": [
            ("BEAR", 830000000.0, 175000000.0, "上修自旧1.20亿(9M扣非已达1.40亿)：假设Q4增速回落且应收账款(3.75亿)计提坏账增加，Q4扣非约0.35亿，全年扣非1.75亿。", "RH04极低现金转化警报：9M M08仅0.060(Q3单季OCF+988万，回款仍远慢于净利)。"),
            ("BASE", 900000000.0, 195000000.0, "上修自旧1.55亿：9M扣非1.40亿、Q3单季0.64亿，假设Q4扣非约0.55亿，全年营收9.0亿、扣非1.95亿。", "基准情景强制扣减应收(+46.3%至3.75亿)与存货(+82.5%至2.65亿)占款，假设全年M08仅0.2-0.4。"),
            ("BULL", 980000000.0, 215000000.0, "上修自旧1.90亿：假设Q4运控核心部件延续高景气且子公司减亏，Q4扣非约0.75亿，全年扣非2.15亿。", "即便上修至乐观情景，12-02隐含PE仍达53.1×(30×PE需扣非3.81亿)。"),
        ],
    },
    "SZ:300607": {
        "calibration_status": "UNCHANGED_ON_TRACK",
        "valuation_scope_basis": "集团总量与“工业机器人及自动化应用系统”混合分部口径(9M该板块10.28亿/+88.83%，毛利率31.97%，纯本体金额仍UNKNOWN)",
        "scenarios": [
            ("BEAR", 2550000000.0, 130000000.0, "沿用R04悲观情景：9M扣非1.17亿完成90.2%，假设Q4 3C大客户结算季节性放缓或减值反复，全年扣非1.30亿。", "9M OCF 3.52亿(M08=2.410)现金流极强，合同资产压降42.40%。"),
            ("BASE", 2800000000.0, 175000000.0, "沿用R04基准情景：9M扣非1.17亿占67.0%(Q3单季0.31亿)，假设Q4确认约0.58亿，全年扣非1.75亿。", "按12-02股价35.77元(+15.99%)测算，基准PE升至97.5×，高倍数消化压力加剧。"),
            ("BULL", 3100000000.0, 230000000.0, "沿用R04乐观情景：假设Q4自动化项目集中验收叠加自产多关节机器人放量，全年扣非2.30亿。", "即使乐观情景隐含PE仍达74.2×(30×PE需扣非5.69亿)。"),
        ],
    },
    "BJ:920593": {
        "calibration_status": "RECALIBRATED_WITH_CSRC_RISK",
        "valuation_scope_basis": "剔除赛仑特并表一次性增厚后的集团内生与直流电机混合分部口径(研究阶段人形新品仍UNKNOWN)；叠加期后2026-11-04/11-25实控人、前董事长及公司被证监会立案调查治理风险",
        "scenarios": [
            ("BEAR", 430000000.0, 40000000.0, "上修自旧0.26亿(9M扣非0.325亿)：假设并表满周年后Q4费用与减值抬升，Q4扣非仅0.075亿，全年扣非0.40亿。", "Q3单季OCF转负(-59万，9M M08=1.519)；9M毛利率降至43.49%(-7.09pp)；证监会立案调查结果存在不确定性。"),
            ("BASE", 470000000.0, 46000000.0, "上修自旧0.36亿：9M扣非0.325亿(Q3单季0.166亿)，假设Q4扣非约0.135亿，全年营收4.70亿、扣非0.46亿。", "股价由25.67元跌至17.00元(-33.77%)后市值32.34亿，对应新基准PE降至70.3×(按旧基准3,600万为89.8×)，但治理与内生增速风险凸显。"),
            ("BULL", 510000000.0, 54000000.0, "上修自旧0.52亿：假设Q4海外及自动化客户交付保持高位，Q4扣非约0.215亿，全年扣非0.54亿。", "30×PE对应扣非1.08亿；须严密跟踪2026Q4/2027H1赛仑特并表满周年后的真实内生增速及证监会立案进展。"),
        ],
    },
}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(p: pathlib.Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def write_lf_text(p: pathlib.Path, s: str) -> None:
    p.write_bytes(s.replace("\r\n", "\n").encode("utf-8"))


def write_lf_csv(p: pathlib.Path, cols: list[str], rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    p.write_bytes(buf.getvalue().encode("utf-8"))


def pct_chg(new_v: float, old_v: float) -> float | None:
    if old_v == 0:
        return None
    return (new_v - old_v) / abs(old_v) * 100.0


def fmt_num(v: float | None, ndigits: int = 2) -> str:
    if v is None:
        return "UNKNOWN"
    return f"{v:.{ndigits}f}"


def load_old_r04_baseline() -> dict[str, dict]:
    old_map: dict[str, dict] = {}
    for rel in ("runs/issues/R04/valuation_scenarios.csv", "runs/issues/R04/tier3_3co/valuation_scenarios.csv"):
        with (ROOT / rel).open("r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                sid = row["security_id"]
                if sid not in old_map:
                    old_map[sid] = {
                        "anchor_period": row["anchor_period"],
                        "close_price_cny": float(row["close_price_cny"]),
                        "total_shares": int(row["total_shares"]),
                        "market_cap_cny": float(row["market_cap_cny"]),
                        "fy2025_rev_cny": float(row["fy2025_rev_cny_fact"]),
                        "fy2025_deducted_np_cny": float(row["fy2025_deducted_np_cny_fact"]),
                        "static_fy2025_deducted_pe": float(row["static_fy2025_deducted_pe_fact"]),
                        "anchor_rev_cny": float(row["anchor_rev_cny_fact"]),
                        "anchor_deducted_np_cny": float(row["anchor_deducted_np_cny_fact"]),
                        "anchor_ocf_cny": float(row["anchor_ocf_cny_fact"]),
                        "scenarios": {},
                    }
                old_map[sid]["scenarios"][row["scenario"]] = {
                    "rev": float(row["fy2026e_rev_cny_assumption"]),
                    "np": float(row["fy2026e_deducted_np_cny_assumption"]),
                    "pe": float(row["implied_fy2026e_deducted_pe"]),
                }
    return old_map


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "q3_pdf_inventory.csv").open("r", encoding="utf-8") as f:
        inv_map = {r["security_id"]: r for r in csv.DictReader(f)}
    prices = json.loads((OUT_DIR / "market_price_snapshot_20261202.json").read_text(encoding="utf-8"))
    old_r04 = load_old_r04_baseline()

    fin_rows = []
    health_rows = []
    scen_rows = []
    comp_rows = []

    for c in COMPANIES_14:
        sid = c["security_id"]
        px = prices["securities"][sid]["close"]
        sh = c["shares_20260930"]
        mcap = round(px * sh, 2)
        gm_9m = round((c["rev_9m_cny"] - c["cost_9m_cny"]) / c["rev_9m_cny"] * 100.0, 2)
        gm_9m_prev = round((c["rev_9m_prev_cny"] - c["cost_9m_prev_cny"]) / c["rev_9m_prev_cny"] * 100.0, 2)
        gm_diff_pp = round(gm_9m - gm_9m_prev, 2)
        m08_9m = round(c["ocf_9m_cny"] / c["np_9m_cny"], 4) if c["np_9m_cny"] > 0 else None

        if c["q3_ocf_direct_cny"] is not None:
            q3_ocf = round(c["q3_ocf_direct_cny"], 2)
            q3_ocf_basis = "DIRECT_Q3_PDF"
        else:
            q3_ocf = round(c["ocf_9m_cny"] - c["ocf_h1_cny"], 2)
            q3_ocf_basis = "DERIVED_9M_MINUS_H1"

        ar_chg = pct_chg(c["ar_end_cny"], c["ar_beg_cny"])
        inv_chg = pct_chg(c["inv_end_cny"], c["inv_beg_cny"])
        cl_chg = pct_chg(c["cl_end_cny"], c["cl_beg_cny"])
        inv_entry = inv_map[sid]

        fin_rows.append({
            "security_id": sid,
            "stock_name": c["stock_name"],
            "pool_group": c["pool_group"],
            "period_9m": "20260930",
            "disclosure_date": inv_entry["disclosure_date"],
            "pdf_source_mode": inv_entry["source_mode"],
            "pdf_path": inv_entry["local_path"],
            "key_page_refs": c["key_page_refs"],
            "close_20261202_cny": f"{px:.2f}",
            "shares_20260930": str(sh),
            "market_cap_20261202_cny": f"{mcap:.2f}",
            "rev_9m_cny": f"{c['rev_9m_cny']:.2f}",
            "rev_9m_yoy_pct": fmt_num(c["rev_9m_yoy_pct"], 2),
            "cost_9m_cny": f"{c['cost_9m_cny']:.2f}",
            "gm_9m_pct": f"{gm_9m:.2f}",
            "gm_9m_yoy_pp": f"{gm_diff_pp:+.2f}",
            "np_9m_cny": f"{c['np_9m_cny']:.2f}",
            "np_9m_yoy_pct": fmt_num(c["np_9m_yoy_pct"], 2),
            "ded_np_9m_cny": f"{c['ded_np_9m_cny']:.2f}",
            "ded_np_9m_yoy_pct": fmt_num(c["ded_np_9m_yoy_pct"], 2),
            "ocf_9m_cny": f"{c['ocf_9m_cny']:.2f}",
            "ocf_9m_yoy_pct": fmt_num(c["ocf_9m_yoy_pct"], 2),
            "m08_9m_ocf_to_np": fmt_num(m08_9m, 4) if m08_9m is not None else "UNDEFINED_BASE",
            "rev_q3_cny": f"{c['rev_q3_cny']:.2f}",
            "rev_q3_yoy_pct": fmt_num(c["rev_q3_yoy_pct"], 2),
            "np_q3_cny": f"{c['np_q3_cny']:.2f}",
            "np_q3_yoy_pct": fmt_num(c["np_q3_yoy_pct"], 2),
            "ded_np_q3_cny": f"{c['ded_np_q3_cny']:.2f}",
            "ded_np_q3_yoy_pct": fmt_num(c["ded_np_q3_yoy_pct"], 2),
            "ocf_q3_cny": f"{q3_ocf:.2f}",
            "q3_ocf_basis": q3_ocf_basis,
            "ar_end_cny": f"{c['ar_end_cny']:.2f}",
            "ar_vs_beg_pct": f"{ar_chg:+.2f}",
            "inv_end_cny": f"{c['inv_end_cny']:.2f}",
            "inv_vs_beg_pct": f"{inv_chg:+.2f}",
            "contract_liab_end_cny": f"{c['cl_end_cny']:.2f}",
            "contract_liab_vs_beg_pct": f"{cl_chg:+.2f}",
            "pure_robot_rev_9m_cny": f"{c['pure_robot_rev_9m']:.2f}" if isinstance(c["pure_robot_rev_9m"], (int, float)) else c["pure_robot_rev_9m"],
            "shares_note": c["shares_note"],
        })

        health_rows.append({
            "security_id": sid,
            "stock_name": c["stock_name"],
            "pool_group": c["pool_group"],
            "check_type": "R04_FALSIFIER_CHECK" if c["pool_group"] == "CORE_R04" else "HOLD_RESTART_TRIGGER_CHECK",
            "verdict": c["health_verdict"],
            "m08_9m": fmt_num(m08_9m, 4) if m08_9m is not None else "UNDEFINED_BASE",
            "ocf_9m_cny": f"{c['ocf_9m_cny']:.2f}",
            "ocf_q3_cny": f"{q3_ocf:.2f}",
            "gm_9m_pct": f"{gm_9m:.2f}",
            "gm_9m_yoy_pp": f"{gm_diff_pp:+.2f}",
            "pure_robot_rev_9m_cny": f"{c['pure_robot_rev_9m']:.2f}" if isinstance(c["pure_robot_rev_9m"], (int, float)) else c["pure_robot_rev_9m"],
            "q3_business_disclosure": c["q3_business_disclosure"],
            "health_detail": c["health_detail"],
        })

        if c["pool_group"] == "CORE_R04":
            old = old_r04[sid]
            cfg = CORE7_SCENARIOS[sid]
            fy25_np = old["fy2025_deducted_np_cny"]
            fy25_rev = old["fy2025_rev_cny"]
            static_pe_new = round(mcap / fy25_np, 2)
            req30_new = round(mcap / 30.0, 2)

            for sc_name, e_rev, e_np, drv, cash_n in cfg["scenarios"]:
                imp_pe = round(mcap / e_np, 2)
                imp_ps = round(mcap / e_rev, 2)
                scen_rows.append({
                    "security_id": sid,
                    "stock_name": c["stock_name"],
                    "price_as_of_date": PRICE_DATE,
                    "anchor_period": "20260930",
                    "record_nature": "FACT_PLUS_SCENARIO_ASSUMPTION",
                    "calibration_status": cfg["calibration_status"],
                    "scenario": sc_name,
                    "close_price_cny": f"{px:.2f}",
                    "total_shares": str(sh),
                    "market_cap_cny": f"{mcap:.2f}",
                    "fy2025_rev_cny_fact": f"{fy25_rev:.2f}",
                    "fy2025_deducted_np_cny_fact": f"{fy25_np:.2f}",
                    "static_fy2025_deducted_pe_fact": f"{static_pe_new:.2f}",
                    "rev_9m_cny_fact": f"{c['rev_9m_cny']:.2f}",
                    "ded_np_9m_cny_fact": f"{c['ded_np_9m_cny']:.2f}",
                    "ocf_9m_cny_fact": f"{c['ocf_9m_cny']:.2f}",
                    "m08_9m_fact": fmt_num(m08_9m, 4),
                    "fy2026e_rev_cny_assumption": f"{e_rev:.2f}",
                    "fy2026e_deducted_np_cny_assumption": f"{e_np:.2f}",
                    "implied_fy2026e_deducted_pe": f"{imp_pe:.2f}",
                    "implied_fy2026e_ps": f"{imp_ps:.2f}",
                    "required_fy2026e_deducted_np_at_30x_pe_cny": f"{req30_new:.2f}",
                    "valuation_scope_basis": cfg["valuation_scope_basis"],
                    "scenario_driver_note": drv,
                    "cash_conversion_sensitivity_note": cash_n,
                })

            old_base_np = old["scenarios"]["BASE"]["np"]
            new_base_np = [s[2] for s in cfg["scenarios"] if s[0] == "BASE"][0]
            pe_on_old_base = round(mcap / old_base_np, 2)
            pe_on_new_base = round(mcap / new_base_np, 2)
            old_m08 = round(old["anchor_ocf_cny"] / (c["np_9m_cny"] if old["anchor_period"] == "20260930" else {
                "SZ:002472": 586654329.98,
                "SZ:300748": 462235981.25,
                "SZ:300503": 232342843.01,
                "SZ:301510": 83737585.69,
                "SZ:300607": 104294455.97,
                "BJ:920593": 17738404.16,
            }[sid]), 4)
            comp_rows.append({
                "security_id": sid,
                "stock_name": c["stock_name"],
                "old_anchor_period": old["anchor_period"],
                "new_anchor_period": "20260930",
                "old_close_20261023_cny": f"{old['close_price_cny']:.2f}",
                "new_close_20261202_cny": f"{px:.2f}",
                "price_chg_pct": f"{pct_chg(px, old['close_price_cny']):+.2f}",
                "old_shares": str(old["total_shares"]),
                "new_shares_20260930": str(sh),
                "shares_chg_pct": f"{pct_chg(float(sh), float(old['total_shares'])):+.2f}",
                "old_mcap_20261023_cny": f"{old['market_cap_cny']:.2f}",
                "new_mcap_20261202_cny": f"{mcap:.2f}",
                "mcap_chg_pct": f"{pct_chg(mcap, old['market_cap_cny']):+.2f}",
                "old_base_2026e_np_cny": f"{old_base_np:.2f}",
                "new_base_2026e_np_cny": f"{new_base_np:.2f}",
                "calibration_status": cfg["calibration_status"],
                "old_implied_base_pe_1023": f"{old['scenarios']['BASE']['pe']:.2f}",
                "new_mcap_on_old_base_pe_1202": f"{pe_on_old_base:.2f}",
                "new_implied_base_pe_1202": f"{pe_on_new_base:.2f}",
                "req_30x_np_1202_cny": f"{req30_new:.2f}",
                "progress_9m_vs_new_base_pct": f"{c['ded_np_9m_cny'] / new_base_np * 100.0:.2f}",
                "old_anchor_ocf_cny": f"{old['anchor_ocf_cny']:.2f}",
                "new_9m_ocf_cny": f"{c['ocf_9m_cny']:.2f}",
                "old_m08": f"{old_m08:.4f}",
                "new_m08_9m": fmt_num(m08_9m, 4),
                "health_verdict": c["health_verdict"],
            })

    write_lf_csv(OUT_DIR / "q3_financials_14co.csv", list(fin_rows[0].keys()), fin_rows)
    write_lf_csv(OUT_DIR / "q3_health_check_14co.csv", list(health_rows[0].keys()), health_rows)
    write_lf_csv(OUT_DIR / "valuation_scenarios_20261202.csv", list(scen_rows[0].keys()), scen_rows)
    write_lf_csv(OUT_DIR / "baseline_comparison_20261202_vs_20261023.csv", list(comp_rows[0].keys()), comp_rows)

    # Compute Jinli A+H discount facts for REPORT.md
    jinli_px = prices["securities"]["SZ:300748"]["close"]
    jinli_hk = prices["securities"]["SZ:300748"]["ah_reference_hk"]
    jinli_a_sh = 1140825581
    jinli_h_sh = 241144516
    jinli_tot_sh = 1381970097
    jinli_h_cny = jinli_hk["close_hkd"] * jinli_hk["hkd_cny_central_parity"]
    jinli_h_disc = (jinli_h_cny / jinli_px - 1.0) * 100.0
    jinli_mcap_a = jinli_px * jinli_tot_sh
    jinli_mcap_split = jinli_px * jinli_a_sh + jinli_h_cny * jinli_h_sh
    jinli_split_diff = (jinli_mcap_split / jinli_mcap_a - 1.0) * 100.0

    # Build concise Markdown REPORT.md
    rep = [
        "# 2026-12-02 轻量聚焦版新时点基线报告（14 家核心+观察池三季报更新）",
        "",
        f"- **新基准日期**：`{PRICE_DATE}`（同日不复权收盘价 × `2026-09-30` 三季报期末总股本） ｜ **对照旧基线**：`{OLD_PRICE_DATE}`（`runs/issues/R04/` 原封不动）",
        f"- **固定构建时间**：`{FIXED_NOW}` ｜ **独立性声明**：历史 `#53` 保持 `OPEN` 未触碰；旧固定基线（`S00~R04`）未做任何修改。",
        "- **合规声明**：所有财务事实均源自官方 2026 年三季报（9M）PDF 原文及已验收 H1 原始底稿；未单列纯机器人收入一律记为 `UNKNOWN`（绝不填零）。情景估值严格区分“事实”与“情景假设”，**不构成目标价预测、买卖建议或收益承诺**。",
        "",
        "## 一、复现命令",
        "```powershell",
        f"$env:B20261202_FIXED_NOW='{FIXED_NOW}'; py runs/baselines/20261202_q3/step_b20261202_build.py; py runs/baselines/20261202_q3/step_b20261202_verify.py",
        "```",
        "",
        "## 二、14 家官方 2026 三季报（9M）PDF 覆盖汇总",
        "- 复用本机 `sources/collection/originals/` 已有官方三季报 **`3` 家**（雷赛智能、天准科技、瑞鹄模具，均已核对无更正版）；从巨潮资讯网新增下载并经 PyMuPDF 校验 **`11` 家**，**`14/14` 全部核验通过**（`q3_pdf_inventory.csv`）。",
        "",
        "## 三、7 家核心标的 `2026-12-02` vs `2026-10-23` 新旧基线对比矩阵",
        "",
        "| 代码 / 名称 | 10-23 收盘 | 12-02 收盘 | 涨跌幅 | 12-02 市值(亿) | 旧26E基准PE | 12-02按旧基准PE | 新26E基准扣非(亿) | 12-02新基准PE | 30×PE所需扣非(亿) | 9M扣非(亿) | 9M OCF(亿) | 9M M08 | Q3单季OCF(亿) | 体检结论 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    fin_by_sid = {r["security_id"]: r for r in fin_rows}
    for cr in comp_rows:
        sid = cr["security_id"]
        fr = fin_by_sid[sid]
        new_base_yi = float(cr["new_base_2026e_np_cny"]) / 1e8
        req30_yi = float(cr["req_30x_np_1202_cny"]) / 1e8
        mcap_yi = float(cr["new_mcap_20261202_cny"]) / 1e8
        ded9m_yi = float(fr["ded_np_9m_cny"]) / 1e8
        ocf9m_yi = float(fr["ocf_9m_cny"]) / 1e8
        ocfq3_yi = float(fr["ocf_q3_cny"]) / 1e8
        rep.append(
            f"| `{sid}` {cr['stock_name']} | {cr['old_close_20261023_cny']} | {cr['new_close_20261202_cny']} | {cr['price_chg_pct']}% | "
            f"{mcap_yi:.2f} | {cr['old_implied_base_pe_1023']}× | {cr['new_mcap_on_old_base_pe_1202']}× | "
            f"{new_base_yi:.2f} | **{cr['new_implied_base_pe_1202']}×** | {req30_yi:.2f} | "
            f"{ded9m_yi:.2f} | {ocf9m_yi:.2f} | {fr['m08_9m_ocf_to_np']} | {ocfq3_yi:+.2f} | `{cr['health_verdict']}` |"
        )

    rep += [
        "",
        "### 核心发现与口径注记（7 家核心池）",
        "- **现金流与 `RH04` 分化（重点体检）**：",
        "  - **昊志机电 (`SZ:300503`)**：Q3 盈利继续超预期（9M 扣非 `3.55亿`、`+265.69%`），且三季报 P7 首次单列“机器人核心功能部件”9M 营收 `2,538.60 万元`（`+152.82%`，占 `1.38%`）；但 Q3 单季 OCF 仅 `+0.20亿`（单季 OCF/净利 `0.144`），**9M `M08` 由 H1 的 `0.222` 进一步走低至 `0.193`**，应收账款较年初 `+49.74%` 至 `11.61亿`，`RH04` 剪刀差未改善。",
        "  - **固高科技 (`SZ:301510`)**：Q3 营收 `+97.36%`、扣非 `+454.70%` 继续提速，Q3 单季 OCF 转正为 `+988万元`、带动 9M OCF 转正至 `+905万元`，但相对 9M 归母 `1.50亿`，**9M `M08` 仅 `0.060`**，应收 `+46.31%` 至 `3.75亿`、存货 `+82.45%` 至 `2.65亿`，`RH04` 仍严峻。",
        "  - **雷赛智能 (`SZ:002979`)**：旧基线已锚定 9M（`OCF -0.52亿`、`Q3单季 -0.95亿`、`M08=-0.172`），待 2026 年报验证 Q4 回款能否回补。",
        "  - **强造血对比**：双环传动（Q3单季扣非同比 `+6.50%`、`M08=1.551`，Q3 单季 OCF `+3.15亿`）、金力永磁（9M营收 `+40.81%`/Q3 `+56.31%`、9M扣非 `+58.93%`/Q3 `+45.35%`，`M08=2.003`，Q3 单季 OCF `+3.17亿`）、拓斯达（`M08=2.410`，Q3 单季 OCF `+2.05亿`）现金兑现扎实。",
        "- **鼎智科技 (`BJ:920593`) 内生与重大期后风险**：9M 营收 `3.35亿`（`+74.67%`）、Q3 单季扣非 `1,656万`（`+222.26%`）明显提速；三季报 P4 归因 **9M 营收与成本增长**受工业自动化落地、医疗国产替代及赛仑特（2025-12 起并表、Q3 尚未满周年）并表带动（Q3 单季扣非高增原因未单独拆分），且 9M 综合毛利率降至 `43.49%`（同比 `-7.09pp`）、Q3 单季 OCF 微负 `-59万元`。更须高度警惕：**期后 `2026-11-04`（公告 `2026-100`）及 `2026-11-25`（公告 `2026-104`）公司先后披露实际控制人/董事苏达、公司及前董事长华荣伟因涉嫌信息披露及减持违法违规收到中国证监会《立案告知书》**，股价较 `10-23` 回撤 **`-33.77%`**。",
        "- **双环传动 (`SZ:002472`) 分拆终止**：三季报 P4-P5 披露已于 `2026-09-21` 股东会决议终止分拆控股子公司环动科技至科创板上市并撤回申请文件；后续关注年报对机器人减速器分部的单列透明度。",
        f"- **金力永磁 (`SZ:300748`) A+H 折价与股本变动注记**：按 `2026-09-30` 资产负债表总股本 `1,381,970,097` 股（含 H 股 `241,144,516` 股，占比 `17.45%`），`2026-12-02` H 股收盘 `{jinli_hk['close_hkd']:.2f}` 港元 × 当日中间价 `{jinli_hk['hkd_cny_central_parity']:.5f}` = `{jinli_h_cny:.2f}` 元，较 A 股 `{jinli_px:.2f}` 元折价 **`{jinli_h_disc:.2f}%`**；分市场合计市值 `{jinli_mcap_split/1e8:.2f}` 亿较全股本按 A 股计价 `{jinli_mcap_a/1e8:.2f}` 亿低 **`{jinli_split_diff:.2f}%`**。另据 `2026-12-02` 翌日披露报表，期后 10 月已注销 `81.36` 万股 H 股（总股本 `1,381,156,497` 股，`-0.06%`），11 月 4 日至 12 月 2 日累计回购待注销 H 股 `682.62` 万股。",
        "",
        "## 四、7 家暂缓 / HOLD 观察池 9M 业绩与“重启触发器”体检",
        "",
        "| 池别 | 代码 / 名称 | 12-02 收盘 | 12-02 市值(亿) | 9M 营收(亿)/同比 | 9M 扣非(亿)/同比 | 9M OCF(亿) | 存货(亿)/较年初 | 合同负债(亿)/较年初 | 9M纯机器人收入 | 重启触发器体检结论 |",
        "|---|---|---:|---:|---|---|---|---|---|---|---|",
    ]

    for fr in fin_rows:
        if fr["pool_group"] == "CORE_R04":
            continue
        hr = [x for x in health_rows if x["security_id"] == fr["security_id"]][0]
        mcap_yi = float(fr["market_cap_20261202_cny"]) / 1e8
        rev_yi = float(fr["rev_9m_cny"]) / 1e8
        ded_yi = float(fr["ded_np_9m_cny"]) / 1e8
        ocf_yi = float(fr["ocf_9m_cny"]) / 1e8
        inv_yi = float(fr["inv_end_cny"]) / 1e8
        cl_yi = float(fr["contract_liab_end_cny"]) / 1e8
        ded_yoy = f"{fr['ded_np_9m_yoy_pct']}%" if fr["ded_np_9m_yoy_pct"] != "UNKNOWN" else "N/A"
        rep.append(
            f"| `{fr['pool_group']}` | `{fr['security_id']}` {fr['stock_name']} | {fr['close_20261202_cny']} | {mcap_yi:.2f} | "
            f"{rev_yi:.2f} ({fr['rev_9m_yoy_pct']}%) | {ded_yi:.2f} ({ded_yoy}) | {ocf_yi:.2f} | "
            f"{inv_yi:.2f} ({fr['inv_vs_beg_pct']}%) | {cl_yi:.2f} ({fr['contract_liab_vs_beg_pct']}%) | "
            f"`{fr['pure_robot_rev_9m_cny']}` | `{hr['verdict']}` |"
        )

    rep += [
        "",
        "### 观察池要点结论",
        "- **7 家均未在三季报触发全面升级/重启条件**（三季报普遍不披露完整分产品表，纯机器人收入均仍 `UNKNOWN`）：",
        "  - **天准科技 (`SH:688003`) 呈最强边际改善信号但仍待年报验证**：9M 新签订单 `35.01亿`（含税金额，`+81.46%`）、在手订单 `30.35亿`（`+72.89%`）、合同负债 `+168.78%` 至 `7.39亿`、9M OCF `+9,699万`（`+209.89%`）；但存货同步攀升至 `20.83亿`（`+75.01%`）、Q3 归母亏损 `-3,203万`（公允价值变动拖累），且天准星智单体现金流及纯具身毛利率未在 Q3 披露，保留高优等待 2026 年报验真。",
        "  - **埃斯顿 (`SZ:002747`) 完成酷卓 100% 收购并表与 H 股上市**（股本扩至 `9.69亿` 股），9M 扣非转正至 `1.16亿`、OCF `2.02亿`（`M08=1.184`）；但 Q3 单季营收同比 `-12.43%`、合同负债较年初 `-18.35%`（`5.87亿 -> 4.79亿`），仍待年报验证酷卓损益与分部毛利率。",
        "  - **蓝思科技 (`SZ:300433`)** 9M 扣非 `-63.07%`（`9.98亿`）、**瑞鹄模具 (`SZ:002997`)** Q3 扣非 `-20.94%` 且资产减值 `-2,421万`、**坤博精工 (`BJ:920570`)** / **翔楼新材 (`SZ:301160`)** / **南山智尚 (`SZ:300918`)** 均未首次单列机器人部件金额及毛利率，维持原 `DEFER`/`HOLD`。",
        "",
        "## 五、交付物清单与自检结论",
        "- `q3_pdf_inventory.csv`、`q3_financials_14co.csv`、`q3_health_check_14co.csv`、`valuation_scenarios_20261202.csv`、`baseline_comparison_20261202_vs_20261023.csv`、`REPORT.md`、`manifest.json`、`review.json`",
    ]
    write_lf_text(OUT_DIR / "REPORT.md", "\n".join(rep) + "\n")

    in_entries = []
    for rel_p in INPUT_PATHS:
        b = read_lf_bytes(ROOT / rel_p)
        in_entries.append({"path": rel_p, "bytes": len(b), "sha256": sha256_bytes(b)})

    deliv_paths = [
        "runs/baselines/20261202_q3/q3_financials_14co.csv",
        "runs/baselines/20261202_q3/q3_health_check_14co.csv",
        "runs/baselines/20261202_q3/valuation_scenarios_20261202.csv",
        "runs/baselines/20261202_q3/baseline_comparison_20261202_vs_20261023.csv",
        "runs/baselines/20261202_q3/REPORT.md",
        "runs/baselines/20261202_q3/step_b20261202_build.py",
        "runs/baselines/20261202_q3/step_b20261202_verify.py",
    ]
    deliv_entries = []
    for rel_p in sorted(deliv_paths):
        b = (ROOT / rel_p).read_bytes()
        deliv_entries.append({"path": rel_p, "bytes": len(b), "sha256": sha256_bytes(b)})

    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in deliv_entries).encode("utf-8"))
    manifest = {
        "artifact": "BASELINE_20261202_Q3_MANIFEST",
        "baseline_date": PRICE_DATE,
        "compared_against_baseline": OLD_PRICE_DATE,
        "fixed_now": FIXED_NOW,
        "review_nature": "SELF_CHECK",
        "manifest_root_digest": root_digest,
        "input_count": len(in_entries),
        "deliverable_count": len(deliv_entries),
        "inputs": in_entries,
        "deliverables": deliv_entries,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "artifact": "BASELINE_20261202_Q3_SELF_CHECK",
        "baseline_date": PRICE_DATE,
        "compared_against_baseline": OLD_PRICE_DATE,
        "generated_at": FIXED_NOW,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_14_count": len(fin_rows),
        "core_r04_count": len(comp_rows),
        "scenarios_count": len(scen_rows),
        "old_baseline_untouched": True,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"Built 20261202_q3 baseline: {len(fin_rows)} companies, {len(scen_rows)} scenarios | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
