#!/usr/bin/env python3
"""Curated glossary and academic-phrase entries from the non-New-Words slides.

Everything here is anchored to a source page. Definitions/examples are only filled
when the slides explicitly provide them; otherwise the card carries the term and its
slide translation so it remains a clean term-review item.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NW_PATH = ROOT / "data" / "nw_entries.json"
OUT_PATH = ROOT / "data" / "extra_entries.json"

SECTION_BY_PAGE = [
    (1, "1.1", "世界淡水资源", 1, 18),
    (1, "1.2", "水资源短缺", 19, 42),
    (1, "1.3", "水文循环", 43, 65),
    (2, "2.1", "给水系统构建", 66, 108),
    (2, "2.2", "需水量", 109, 124),
    (3, "3.1", "法规框架与标准体系", 125, 140),
    (3, "3.2", "水质指标", 141, 158),
    (3, "3.3", "差异化标准", 159, 164),
    (3, "3.4", "水质评价与 WQI", 165, 179),
    (4, "4.1", "水净化过程", 180, 214),
    (5, "5.1", "废水来源", 215, 222),
    (5, "5.2", "废水收集系统", 223, 229),
    (5, "5.3", "系统组成与设计", 230, 240),
    (5, "5.4", "运行与维护", 241, 257),
    (6, "6.1", "废水特性", 258, 263),
    (6, "6.2", "污水处理阶段", 264, 283),
    (6, "6.3", "污泥处理", 284, 299),
    (7, "7.1", "研究基础与报告类型", 300, 320),
    (7, "7.2", "论文引言与方法", 321, 330),
    (7, "7.3", "结果、讨论与摘要", 331, 366),
]

# (section, page, term, pos, Chinese)
SIMPLE_TERMS = [
    # 1.1
    ("1.1", 4, "Rainwater", "n.", "雨水"),
    ("1.1", 4, "Natural surface water", "n.", "天然地表水"),
    ("1.1", 5, "Ocean", "n.", "海洋"),
    ("1.1", 5, "Lake", "n.", "湖泊"),
    ("1.1", 5, "River", "n.", "河流"),
    ("1.1", 6, "Rainwater collection", "n.", "雨水收集"),
    ("1.1", 6, "Domestic purpose", "n.", "生活用水"),
    ("1.1", 6, "Drinking", "n.", "饮用水"),
    ("1.1", 6, "Livestock", "n.", "牲畜用水"),
    ("1.1", 6, "Fire fighting", "n.", "消防用水"),
    # 1.2
    ("1.2", 22, "Population growth", "n.", "人口增长"),
    ("1.2", 22, "Pollution", "n.", "污染"),
    ("1.2", 22, "Over-extraction", "n.", "过度开采"),
    ("1.2", 22, "Uneven distribution", "n.", "分布不均"),
    ("1.2", 23, "Drought", "n.", "干旱"),
    ("1.2", 23, "Overuse of aquifers", "n.", "含水层过度开采"),
    ("1.2", 23, "Harm to ecosystems from water diversion", "n.", "水资源调配对生态系统的危害"),
    ("1.2", 23, "Reduced agricultural productivity", "n.", "农业生产力下降"),
    ("1.2", 23, "Increased costs for water treatment and infrastructure", "n.", "水处理和基础设施成本增加"),
    # 1.3
    ("1.3", 43, "Liquid", "n.", "液态"),
    ("1.3", 43, "Solid", "n.", "固态"),
    ("1.3", 43, "Gas", "n.", "气态"),
    # 2.1
    ("2.1", 68, "Water source", "n.", "水源"),
    ("2.1", 68, "Water intake structure", "n.", "取水构筑物"),
    ("2.1", 68, "Water treatment plant", "n.", "水处理厂；净水厂"),
    ("2.1", 68, "Water distribution system", "n.", "配水系统"),
    ("2.1", 68, "Water storage facilities", "n.", "调蓄构筑物"),
    ("2.1", 68, "Water main", "n.", "给水干管"),
    ("2.1", 68, "Water tower", "n.", "水塔"),
    ("2.1", 68, "Reservoir", "n.", "水库"),
    ("2.1", 68, "Clean water tank", "n.", "清水池"),
    ("2.1", 71, "River intake structure", "n.", "河流取水构筑物"),
    ("2.1", 71, "Lake intake structure", "n.", "湖泊取水构筑物"),
    ("2.1", 71, "Reservoir intake structure", "n.", "水库取水构筑物"),
    ("2.1", 71, "Groundwater well", "n.", "地下水井"),
    ("2.1", 76, "Water distribution network", "n.", "配水管网；供水管网"),
    ("2.1", 77, "Branching / tree layout", "n.", "树状网"),
    ("2.1", 77, "Grid layout", "n.", "环状网"),
    ("2.1", 77, "Looped layout", "n.", "环状布置"),
    ("2.1", 78, "Water storage tanks", "n.", "储水罐；蓄水池；水塔"),
    ("2.1", 93, "Pump", "n.", "水泵"),
    ("2.1", 93, "Water pressure", "n.", "水压"),
    # 2.2
    ("2.2", 109, "Domestic water demand", "n.", "生活需水量"),
    ("2.2", 109, "Commercial water demand", "n.", "商业需水量"),
    ("2.2", 109, "Industrial water demand", "n.", "工业需水量"),
    ("2.2", 109, "Public water demand", "n.", "公共需水量"),
    ("2.2", 109, "System losses water demand", "n.", "管网漏失需水量"),
    ("2.2", 111, "Water demand for fire", "n.", "消防需水量"),
    ("2.2", 111, "System water loss / leakage", "n.", "系统漏损水量"),
    ("2.2", 112, "Average daily consumption", "n.", "日均用水量"),
    ("2.2", 112, "Peak rate of demand", "n.", "峰值用水量"),
    ("2.2", 112, "Plumbing and pipe size", "n.", "管道系统与管径"),
    ("2.2", 112, "Pressure losses", "n.", "压力损失"),
    ("2.2", 112, "Storage requirements", "n.", "蓄水要求"),
    ("2.2", 113, "Population & socio-economic drivers", "n.", "人口与社会经济驱动因素"),
    ("2.2", 113, "Climatic & environmental conditions", "n.", "气候与环境条件"),
    ("2.2", 113, "System efficiency & operational management", "n.", "系统效率与运行管理"),
    # 3.1
    ("3.1", 127, "WHO Guidelines for Drinking-water Quality", "n.", "世界卫生组织《饮用水水质准则》"),
    ("3.1", 127, "USEPA National Primary Drinking Water Regulations", "n.", "美国环保署国家一级饮用水法规"),
    ("3.1", 127, "Chinese Drinking Water Quality Standards – GB 5749", "n.", "中国生活饮用水卫生标准"),
    ("3.1", 128, "GB 3838-2002", "n.", "《地表水环境质量标准》"),
    # 3.2
    ("3.2", 141, "Inorganic ions", "n.", "无机离子"),
    ("3.2", 141, "Suspended solids", "n.", "悬浮固体"),
    ("3.2", 141, "Trace elements and heavy metals", "n.", "痕量元素与重金属"),
    ("3.2", 141, "Microbiological contaminants", "n.", "微生物污染物"),
    ("3.2", 141, "Human-made organic compounds", "n.", "人为有机化合物"),
    ("3.2", 142, "Calcium (Ca²⁺)", "n.", "钙"),
    ("3.2", 142, "Magnesium (Mg²⁺)", "n.", "镁"),
    ("3.2", 142, "Sodium (Na⁺)", "n.", "钠"),
    ("3.2", 142, "Chloride (Cl⁻)", "n.", "氯化物"),
    ("3.2", 142, "Sulfate (SO₄²⁻)", "n.", "硫酸盐"),
    ("3.2", 142, "Bicarbonate (HCO₃⁻)", "n.", "碳酸氢盐"),
    ("3.2", 142, "Nitrate (NO₃⁻)", "n.", "硝酸盐"),
    ("3.2", 143, "Silt", "n.", "粉砂"),
    ("3.2", 143, "Clay", "n.", "黏土"),
    ("3.2", 143, "Muddy", "adj.", "浑浊的"),
    ("3.2", 143, "Debris", "n.", "碎片"),
    ("3.2", 143, "Sediment", "n.", "沉积物"),
    ("3.2", 143, "Particle size", "n.", "粒径"),
    ("3.2", 144, "Arsenic (As)", "n.", "砷"),
    ("3.2", 144, "Fluoride (F⁻)", "n.", "氟化物"),
    ("3.2", 144, "Iron (Fe)", "n.", "铁"),
    ("3.2", 144, "Manganese (Mn)", "n.", "锰"),
    ("3.2", 144, "Mercury (Hg)", "n.", "汞"),
    ("3.2", 144, "Cadmium (Cd)", "n.", "镉"),
    ("3.2", 144, "Lead (Pb)", "n.", "铅"),
    ("3.2", 144, "Chromium (Cr)", "n.", "铬"),
    ("3.2", 144, "Copper (Cu)", "n.", "铜"),
    ("3.2", 145, "Bacteria", "n.", "细菌"),
    ("3.2", 145, "Viruses", "n.", "病毒"),
    ("3.2", 145, "Giardia", "n.", "贾第鞭毛虫"),
    ("3.2", 145, "Cryptosporidium", "n.", "隐孢子虫"),
    ("3.2", 145, "Algae", "n.", "藻类"),
    ("3.2", 146, "Pesticides", "n.", "农药"),
    ("3.2", 146, "Herbicides", "n.", "除草剂"),
    ("3.2", 146, "Insecticides", "n.", "杀虫剂"),
    ("3.2", 146, "Pharmaceuticals", "n.", "药物类"),
    ("3.2", 146, "Industrial solvents", "n.", "工业溶剂类"),
    ("3.2", 146, "Fertilizer", "n.", "肥料"),
    ("3.2", 146, "Nitrogen", "n.", "氮"),
    ("3.2", 146, "Phosphorus", "n.", "磷"),
    ("3.2", 147, "Physical indicators", "n.", "物理指标"),
    ("3.2", 147, "Chemical indicators", "n.", "化学指标"),
    ("3.2", 147, "Biological indicators", "n.", "生物学指标"),
    ("3.2", 148, "Taste and odor", "n.", "味道与气味"),
    ("3.2", 148, "Acidity", "n.", "酸度"),
    ("3.2", 148, "Solids", "n.", "固体"),
    ("3.2", 148, "Protozoa", "n.", "原生动物"),
    # 3.2 parameters
    ("3.2", 149, "Temperature", "n.", "温度"),
    ("3.2", 149, "Turbidity", "n.", "浊度"),
    ("3.2", 149, "Color", "n.", "色度"),
    ("3.2", 149, "TDS – Total Dissolved Solids", "n.", "总溶解固体"),
    ("3.2", 149, "EC – Electrical Conductivity", "n.", "电导率"),
    ("3.2", 150, "pH", "n.", "pH值"),
    ("3.2", 150, "Alkalinity", "n.", "碱度"),
    ("3.2", 150, "Hardness", "n.", "硬度"),
    ("3.2", 150, "DO – Dissolved Oxygen", "n.", "溶解氧"),
    ("3.2", 150, "BOD – Biochemical Oxygen Demand", "n.", "生化需氧量"),
    ("3.2", 150, "COD – Chemical Oxygen Demand", "n.", "化学需氧量"),
    # 3.3
    ("3.3", 128, "Class I", "n.", "Ⅰ类水"),
    ("3.3", 128, "Class II", "n.", "Ⅱ类水"),
    ("3.3", 128, "Class III", "n.", "Ⅲ类水"),
    ("3.3", 128, "Class IV", "n.", "Ⅳ类水"),
    ("3.3", 128, "Class V", "n.", "Ⅴ类水"),
    ("3.3", 128, "Excellent", "adj.", "优良"),
    ("3.3", 128, "Good", "adj.", "良好"),
    ("3.3", 128, "Lightly polluted", "adj.", "轻度污染"),
    ("3.3", 128, "Moderately polluted", "adj.", "中度污染"),
    # 3.4
    ("3.4", 165, "Water quality monitoring", "n.", "水质监测"),
    ("3.4", 165, "Water quality assessment", "n.", "水质评估"),
    ("3.4", 165, "Engineering design", "n.", "工程设计"),
    ("3.4", 165, "Environmental management", "n.", "环境管理"),
    ("3.4", 166, "Analysis", "n.", "分析"),
    ("3.4", 166, "Data interpretation", "n.", "数据解释"),
    ("3.4", 167, "Water Quality Index (WQI)", "n.", "水质指数（WQI）"),
    # 4.1
    ("4.1", 182, "Screening", "n.", "筛网"),
    ("4.1", 182, "Coagulation-Flocculation", "n.", "混凝-絮凝"),
    ("4.1", 182, "Conventional drinking water treatment", "n.", "常规饮用水处理"),
    ("4.1", 185, "Aluminum sulfate (alum)", "n.", "硫酸铝（明矾）"),
    ("4.1", 185, "Ferric chloride", "n.", "氯化铁"),
    ("4.1", 196, "Clarified water", "n.", "澄清后的水"),
    ("4.1", 198, "Backwashed filter", "n.", "反冲洗过滤器"),
    # 5.1
    ("5.1", 219, "Design flow", "n.", "设计流量"),
    ("5.1", 219, "Peak flow", "n.", "峰值流量"),
    # 5.2
    ("5.2", 223, "Separate system", "n.", "分流制"),
    ("5.2", 224, "Combined system", "n.", "合流制"),
    ("5.2", 225, "Combined Sewer Overflow (CSO)", "n.", "合流制溢流"),
    ("5.2", 229, "Storm drain", "n.", "雨水管；排水沟"),
    # 5.3
    ("5.3", 231, "Gravity pipes", "n.", "重力管"),
    ("5.3", 231, "Control structures", "n.", "控制构筑物"),
    ("5.3", 231, "Force main", "n.", "压力管"),
    ("5.3", 232, "PVC", "n.", "聚氯乙烯管材"),
    ("5.3", 232, "Ductile iron", "n.", "球墨铸铁"),
    # 5.4
    ("5.4", 243, "Infiltration and inflow", "n.", "入渗与流入"),
    ("5.4", 245, "Regular inspection", "n.", "定期检查"),
    ("5.4", 245, "Cleaning and flushing pipes", "n.", "清洁和冲洗管道"),
    ("5.4", 245, "Rehabilitation of damaged pipes", "n.", "修复损坏的管道"),
    ("5.4", 245, "Repair of defects to reduce infiltration/inflow", "n.", "修复缺陷以减少入渗/流入"),
    # 6.1
    ("6.1", 259, "Wastewater", "n.", "废水"),
    ("6.1", 260, "Wastewater treatment", "n.", "污水处理"),
    ("6.1", 261, "Wastewater contaminants", "n.", "废水污染物"),
    ("6.1", 261, "Organic matter", "n.", "有机物"),
    ("6.1", 261, "Nutrients", "n.", "营养物"),
    ("6.1", 261, "Inorganic matter", "n.", "无机物"),
    # 6.2
    ("6.2", 264, "Tertiary treatment", "n.", "三级处理"),
    ("6.2", 265, "Fats, oils and greases", "n.", "脂肪、油和油脂"),
    ("6.2", 265, "Sand, gravel and rocks", "n.", "沙子、砾石和岩石"),
    ("6.2", 265, "Large settleable solids", "n.", "大型可沉降固体"),
    ("6.2", 265, "Floating materials", "n.", "漂浮物"),
    ("6.2", 266, "Bar screens", "n.", "格栅"),
    ("6.2", 266, "Grinding", "n.", "研磨"),
    ("6.2", 266, "Grit chamber", "n.", "沉砂池"),
    ("6.2", 266, "Primary sedimentation tank", "n.", "初沉池"),
    ("6.2", 270, "Biological treatment", "n.", "生物处理"),
    ("6.2", 270, "Trickling filter", "n.", "滴滤池"),
    ("6.2", 270, "Oxidation ponds", "n.", "氧化塘"),
    ("6.2", 271, "Aeration tank", "n.", "曝气池"),
    ("6.2", 271, "Aeration source", "n.", "曝气源"),
    ("6.2", 273, "Secondary clarifiers", "n.", "二沉池"),
    ("6.2", 273, "Activated sludge outflow line", "n.", "活性污泥出流管"),
    ("6.2", 273, "Effluent outflow line", "n.", "出水出流管"),
    ("6.2", 275, "Ozonation", "n.", "臭氧化"),
    ("6.2", 275, "UV light radiation", "n.", "紫外线辐射"),
    ("6.2", 282, "Nitrogen removal", "n.", "氮去除"),
    ("6.2", 282, "Phosphorus removal", "n.", "磷去除"),
    ("6.2", 282, "Advanced treatment", "n.", "深度处理"),
    ("6.2", 282, "Sludge treatment", "n.", "污泥处理"),
    # 6.3
    ("6.3", 284, "Primary sludge", "n.", "初沉污泥"),
    ("6.3", 284, "Secondary sludge", "n.", "二沉污泥"),
    ("6.3", 284, "Untreated sludge", "n.", "未处理污泥"),
    ("6.3", 285, "Reduce odors", "v.", "减少气味"),
    ("6.3", 285, "Remove water, reduce volume", "v.", "去除水分、减少体积"),
    ("6.3", 285, "Decompose organic matter", "v.", "分解有机物"),
    ("6.3", 286, "Physical sludge treatment", "n.", "物理污泥处理"),
    ("6.3", 286, "Mechanical pressing", "n.", "机械压榨"),
    ("6.3", 286, "Sludge cake", "n.", "泥饼"),
    ("6.3", 287, "Biological sludge treatment", "n.", "生物污泥处理"),
    ("6.3", 287, "Aerobic digestion", "n.", "好氧消化"),
    ("6.3", 287, "Anaerobic digestion", "n.", "厌氧消化"),
    ("6.3", 287, "Composting", "n.", "堆肥"),
    # 7.1
    ("7.1", 301, "Research", "n.", "研究"),
    ("7.1", 302, "Basic research", "n.", "基础研究"),
    ("7.1", 302, "Applied research", "n.", "应用研究"),
    ("7.1", 303, "Laboratory report", "n.", "实验报告"),
    ("7.1", 303, "Field/Site report", "n.", "现场考察报告"),
    ("7.1", 304, "Project proposal", "n.", "项目建议书；开题报告"),
    ("7.1", 304, "Engineering design report", "n.", "工程设计报告"),
    ("7.1", 305, "Graduation thesis", "n.", "毕业论文；学位论文"),
    ("7.1", 305, "Journal article", "n.", "期刊论文"),
    ("7.1", 306, "Scientific paper", "n.", "科学论文"),
    ("7.1", 310, "IMRAD", "n.", "IMRAD 研究论文格式"),
    ("7.1", 310, "Introduction", "n.", "引言"),
    ("7.1", 310, "Methods", "n.", "方法"),
    ("7.1", 310, "Results", "n.", "结果"),
    ("7.1", 310, "Discussion", "n.", "讨论"),
    # 7.2
    ("7.2", 324, "Passive voice", "n.", "被动语态"),
    ("7.2", 324, "Active voice", "n.", "主动语态"),
    # 7.3
    ("7.3", 338, "Tables", "n.", "表格"),
    ("7.3", 339, "Figures", "n.", "图表"),
    ("7.3", 339, "Text", "n.", "文字"),
    ("7.3", 341, "Increase", "v.", "增加"),
    ("7.3", 341, "Decrease", "v.", "减少"),
    ("7.3", 341, "Stay the same", "phr.", "保持不变"),
    ("7.3", 341, "Change", "v.", "变化"),
    ("7.3", 348, "Suggests", "v.", "表明；暗示"),
    ("7.3", 348, "Indicates", "v.", "指出"),
    ("7.3", 348, "May / Might", "modal v.", "可能"),
    ("7.3", 349, "Could", "modal v.", "可能；可以"),
    ("7.3", 349, "Relatively", "adv.", "相对地"),
    ("7.3", 359, "Abstract", "n.", "摘要"),
    ("7.3", 360, "Background", "n.", "背景"),
    ("7.3", 360, "Conclusion", "n.", "结论"),
    ("7.3", 364, "Citations & references", "n.", "引用与参考文献"),
    ("7.3", 364, "Plagiarism", "n.", "抄袭"),
    ("7.3", 364, "In-text citation", "n.", "正文引用"),
    ("7.3", 365, "APA format", "n.", "APA格式"),
    ("7.3", 365, "Alphabetical order", "n.", "按字母顺序排列"),
    ("7.3", 365, "Hanging indent", "n.", "悬挂缩进"),
    ("7.3", 365, "DOI or URL", "n.", "DOI或URL"),
]

# (section, page, term, pos, Chinese, definition_en, definition_zh, example_en, example_zh)
RICH_TERMS = [
    (
        "1.1", 5, "Fresh Surface Water", "n.", "淡水地表水",
        "Rivers, lakes, and reservoirs excluding oceans.",
        "河流、湖泊和水库，不包括海洋。", "", "",
    ),
    (
        "1.2", 19, "Physical (absolute) water scarcity", "n.", "物理性（绝对）水资源短缺",
        "Insufficient natural water resources to supply a region's demand.",
        "天然水资源不足以满足某一地区的需求。", "", "",
    ),
    (
        "1.2", 19, "Economic water scarcity", "n.", "经济型水资源短缺",
        "Caused by a lack of investment in infrastructure or technology.",
        "由基础设施或技术投资不足造成。", "", "",
    ),
    (
        "1.2", 23, "Lack of safe drinking water", "n.", "缺乏安全饮用水",
        "", "", "", "",
    ),
    (
        "2.1", 67, "Water supply system", "n.", "给水系统",
        "The entire infrastructure that collects, treats, and distributes water to consumers.",
        "集水、水处理并将水输送分配至用户的整套基础设施。", "", "",
    ),
    (
        "2.1", 77, "Branching / tree layout", "n.", "树状网",
        "Simple but has dead ends.",
        "形式简单，但存在死端（盲管）。", "", "",
    ),
    (
        "2.1", 77, "Grid layout", "n.", "环状网",
        "Interconnected blocks.",
        "相互连通的管段。", "", "",
    ),
    (
        "2.1", 77, "Looped layout", "n.", "环状布置",
        "Multiple flow paths.",
        "有多条水流通路。", "", "",
    ),
    (
        "2.2", 109, "Water demand", "n.", "需水量",
        "The total volume of water required by a community to sustain daily activities.",
        "一个社区维持日常活动所需的总水量。", "", "",
    ),
    (
        "2.2", 114, "Water consumption", "n.", "用水量",
        "The quantity of water that the consumer actually uses; it does not include water loss.",
        "用户实际使用的水量，不包含水量损失。", "", "",
    ),
    (
        "3.1", 126, "Water quality standards", "n.", "水质标准",
        "Legally enforceable or recommended limits on the concentration of contaminants in water, established to protect public health and the environment.",
        "对水中污染物浓度设定的法定强制限值或推荐限值，旨在保护公众健康与生态环境。", "", "",
    ),
    (
        "3.2", 149, "Temperature", "n.", "温度",
        "Heat level of water.", "水的热量水平。", "", "°C",
    ),
    (
        "3.2", 149, "Turbidity", "n.", "浊度",
        "Cloudiness from suspended particles.", "由悬浮颗粒造成的浑浊程度。", "", "NTU",
    ),
    (
        "3.2", 149, "Color", "n.", "色度",
        "Appearance from dissolved substances.", "由溶解性物质造成的外观颜色。", "", "Hazen units",
    ),
    (
        "3.2", 149, "TDS – Total Dissolved Solids", "n.", "总溶解固体",
        "Total dissolved solids concentration.", "水中溶解性固体的总浓度。", "", "mg/L",
    ),
    (
        "3.2", 149, "EC – Electrical Conductivity", "n.", "电导率",
        "Ability to conduct electricity.", "水体导电的能力。", "", "μS/cm",
    ),
    (
        "3.2", 150, "pH", "n.", "pH值",
        "Acidity or basicity.", "水体的酸碱性。", "", "无量纲",
    ),
    (
        "3.2", 150, "Alkalinity", "n.", "碱度",
        "Capacity to neutralize acids.", "中和酸的能力。", "", "mg/L as CaCO₃",
    ),
    (
        "3.2", 150, "Hardness", "n.", "硬度",
        "Ca²⁺ and Mg²⁺ concentration.", "钙离子和镁离子的浓度。", "", "mg/L as CaCO₃",
    ),
    (
        "3.2", 150, "DO – Dissolved Oxygen", "n.", "溶解氧",
        "Oxygen dissolved in water.", "溶解在水中的氧气。", "", "mg/L",
    ),
    (
        "3.2", 150, "BOD – Biochemical Oxygen Demand", "n.", "生化需氧量",
        "Oxygen consumed by microorganisms.", "微生物分解有机物所消耗的氧量。", "", "mg/L",
    ),
    (
        "3.2", 150, "COD – Chemical Oxygen Demand", "n.", "化学需氧量",
        "Oxygen required for chemical oxidation.", "化学氧化所需的氧量。", "", "mg/L",
    ),
    (
        "3.3", 128, "Class I", "n.", "Ⅰ类水",
        "Source water, national nature reserves; excellent quality.",
        "源头水、国家自然保护区；水质优良。", "", "",
    ),
    (
        "3.3", 128, "Class II", "n.", "Ⅱ类水",
        "Drinking water source in primary protected areas, rare fish habitats, and fish spawning grounds; excellent quality.",
        "集中式生活饮用水地表水源地一级保护区、珍稀水生生物栖息地、鱼虾类产卵场等；水质优良。", "", "",
    ),
    (
        "3.3", 128, "Class III", "n.", "Ⅲ类水",
        "Drinking water source in secondary protected areas, fish overwintering and migration channels, aquaculture, and swimming; good quality.",
        "集中式生活饮用水地表水源地二级保护区、鱼虾类越冬场、洄游通道、水产养殖区及游泳区；水质良好。", "", "",
    ),
    (
        "3.3", 128, "Class IV", "n.", "Ⅳ类水",
        "General industrial water and recreational water without direct human contact; lightly polluted.",
        "一般工业用水区及人体非直接接触的娱乐用水区；轻度污染。", "", "",
    ),
    (
        "3.3", 128, "Class V", "n.", "Ⅴ类水",
        "Agricultural water and general landscape water; moderately polluted.",
        "农业用水区及一般景观要求水域；中度污染。", "", "",
    ),
    (
        "3.4", 166, "Water quality monitoring", "n.", "水质监测",
        "The regular measurement of physical, chemical, and biological parameters to assess water quality and ensure compliance with standards.",
        "对物理、化学和生物指标进行定期测定，以评估水质并确保达标。", "", "",
    ),
    (
        "3.4", 167, "Water quality assessment", "n.", "水质评估",
        "The process of interpreting parameter data to determine the overall condition of water.",
        "解释指标数据以判断水体总体状况的过程。", "", "",
    ),
    (
        "3.4", 167, "Water Quality Index (WQI)", "n.", "水质指数（WQI）",
        "A numerical expression of overall water quality that combines multiple parameters into a single score.",
        "将多项指标综合为一个分数，用来数值化表达水质总体状况。", "", "",
    ),
    (
        "4.1", 181, "Water purification system", "n.", "水净化系统",
        "A multi-stage process designed to treat water from natural sources and turn it into safe drinking water or water fit for industrial use.",
        "处理河流、湖泊或地下水等多阶段过程，将原水转化为安全饮用水或适合特定工业用途的水。", "", "",
    ),
    (
        "4.1", 183, "Screening", "n.", "筛网",
        "Removing large debris such as leaves and floating objects from raw water.",
        "从原水中去除大块杂物，如树叶和漂浮物。", "", "",
    ),
    (
        "4.1", 196, "Clarified water", "n.", "澄清后的水",
        "Water collected from the top after suspended particles settle.",
        "悬浮颗粒沉降后从上层收集的水。", "", "",
    ),
    (
        "5.1", 219, "Design flow", "n.", "设计流量",
        "The planned amount of water the system will handle.",
        "系统计划处理的水量。", "", "",
    ),
    (
        "5.1", 219, "Peak flow", "n.", "峰值流量",
        "The maximum amount of water the system will handle.",
        "系统需要处理的最大水量。", "", "",
    ),
    (
        "5.2", 223, "Separate system", "n.", "分流制",
        "Sanitary sewers and storm sewers are separate pipes.",
        "生活污水管和雨水管是分开的两套管道。", "", "",
    ),
    (
        "5.2", 224, "Combined system", "n.", "合流制",
        "One pipe carries both sanitary sewage and stormwater.",
        "同一根管道同时输送生活污水和雨水。", "", "",
    ),
    (
        "5.2", 225, "Combined Sewer Overflow (CSO)", "n.", "合流制溢流",
        "Overflow of untreated sewage when a combined system cannot handle heavy rain.",
        "合流制系统无法处理暴雨径流时，未处理污水直接溢流。", "", "",
    ),
    (
        "5.3", 233, "Force main", "n.", "压力管",
        "A pressurized pipe that carries wastewater from a pumping station.",
        "从泵站输送废水的加压管道。", "", "",
    ),
    (
        "6.1", 259, "Wastewater", "n.", "废水",
        "Waste material that includes industrial liquid waste and sewage collected in towns and urban areas and treated at wastewater treatment plants.",
        "包括工业废液和城市生活污水、在污水处理厂集中处理的废弃物质。", "", "",
    ),
    (
        "6.1", 260, "Wastewater treatment", "n.", "污水处理",
        "The process of removing contaminants from wastewater and household sewage using physical, chemical, and biological processes.",
        "利用物理、化学和生物过程去除废水及生活污水中污染物的过程。", "", "",
    ),
    (
        "6.1", 261, "Organic matter", "n.", "有机物",
        "Human waste, food scraps, and oils.",
        "人类排泄物、食物残渣和油脂。", "", "",
    ),
    (
        "6.3", 284, "Primary sludge", "n.", "初沉污泥",
        "Sludge from primary treatment; it usually has strong odors.",
        "一级处理产生的污泥，通常有强烈气味。", "", "",
    ),
    (
        "6.3", 284, "Secondary sludge", "n.", "二沉污泥",
        "Sludge from secondary treatment; it has a high concentration of microorganisms.",
        "二级处理产生的污泥，含有高浓度微生物。", "", "",
    ),
    (
        "6.3", 284, "Untreated sludge", "n.", "未处理污泥",
        "Sludge that is about 97% water.",
        "含水率约为97%的污泥。", "", "",
    ),
    (
        "6.3", 286, "Mechanical pressing", "n.", "机械压榨",
        "Using machines such as centrifuges to squeeze water out of sludge.",
        "使用离心机等机械将污泥中的水分挤出。", "", "",
    ),
    (
        "6.3", 286, "Sludge cake", "n.", "泥饼",
        "Dried sludge produced after dewatering.",
        "脱水后形成的干燥污泥。", "", "",
    ),
    (
        "6.3", 287, "Aerobic digestion", "n.", "好氧消化",
        "Bacteria break down sludge with oxygen.",
        "细菌在有氧条件下分解污泥。", "", "",
    ),
    (
        "6.3", 287, "Anaerobic digestion", "n.", "厌氧消化",
        "Bacteria break down sludge without oxygen.",
        "细菌在无氧条件下分解污泥。", "", "",
    ),
    (
        "6.3", 287, "Composting", "n.", "堆肥",
        "Using bacteria and fungi to turn sludge into a soil-like material.",
        "利用细菌和真菌将污泥转化为类似土壤的物质。", "", "",
    ),
    (
        "7.1", 301, "Research", "n.", "研究",
        "The systematic investigation or study of things in our environment to establish facts and gain new information and understanding.",
        "对环境中的事物进行系统调查或研究，以确立事实并获得新的信息和理解。", "", "",
    ),
    (
        "7.1", 302, "Basic research", "n.", "基础研究",
        "Research to discover new knowledge and understand how nature works.",
        "为了发现新知识并理解自然规律。", "Studying the chemical reaction of alum at a microscopic level.", "在微观层面研究明矾的化学反应。",
    ),
    (
        "7.1", 302, "Applied research", "n.", "应用研究",
        "Research to solve a specific, real-world problem.",
        "为了解决特定的现实问题。", "Testing which filter is best for Qingdao's tap water.", "测试哪种过滤器最适合青岛的自来水。",
    ),
    (
        "7.1", 303, "Laboratory report", "n.", "实验报告",
        "A report on tests and experiments.", "关于测试和实验的报告。",
        "Testing which coagulant removes turbidity best.", "测试哪种混凝剂去除浊度效果最好。",
    ),
    (
        "7.1", 303, "Field/Site report", "n.", "现场考察报告",
        "A report summarizing a visit to a real location.", "总结实地考察情况的报告。",
        "Visiting a local wastewater plant to check its operation.", "参观当地污水处理厂以检查其运行情况。",
    ),
    (
        "7.1", 304, "Project proposal", "n.", "项目建议书；开题报告",
        "A document to get approval or funding for a new project.", "用于获得新项目批准或资金的文件。",
        "Proposing a study to upgrade Qingdao's sewer system.", "提议开展升级青岛下水道系统的研究。",
    ),
    (
        "7.1", 304, "Engineering design report", "n.", "工程设计报告",
        "Documentation of a finished design task.", "完成设计任务的文档。",
        "A report detailing the design of a new pumping station.", "详细说明新泵站设计的报告。",
    ),
    (
        "7.1", 305, "Graduation thesis", "n.", "毕业论文；学位论文",
        "A large, final academic report for your degree.", "为获得学位而写的大型最终学术报告。",
        "A 50-page thesis on sustainable drainage design.", "一份50页的关于可持续排水设计的论文。",
    ),
    (
        "7.1", 305, "Journal article", "n.", "期刊论文",
        "A paper published in a professional journal.", "发表在专业期刊上的论文。",
        "A paper in Water Research about heavy metal removal.", "发表在《Water Research》上关于重金属去除的论文。",
    ),
    (
        "7.1", 306, "Scientific paper", "n.", "科学论文",
        "A written report of your research, whose purpose is to share new knowledge with other engineers.",
        "研究成果的书面报告，目的是与其他工程师分享新知识。", "", "",
    ),
    (
        "7.1", 310, "IMRAD", "n.", "IMRAD 研究论文格式",
        "An acronym for the common sections of a scientific paper: Introduction, Methods, Results, And Discussion.",
        "科学研究论文常见结构的首字母缩略词：引言、方法、结果和讨论。", "", "",
    ),
    (
        "7.2", 324, "Passive voice", "n.", "被动语态",
        "A voice used in the Methods section because the action is more important than the person.",
        "方法部分常用被动语态，因为动作本身比执行者更重要。",
        "Samples were collected from the river.", "样本从河里被收集。",
    ),
    (
        "7.2", 324, "Active voice", "n.", "主动语态",
        "A voice in which the subject performs the action.",
        "主语执行动作的语态。",
        "We collected samples from the river.", "我们从河里收集了样本。",
    ),
    (
        "7.3", 341, "Increase", "v.", "增加",
        "To become larger or higher; synonyms: rise, grow, go up.",
        "变大或变高；同义词：rise, grow, go up。",
        "The BOD level increased after treatment.", "处理后，BOD水平上升。",
    ),
    (
        "7.3", 341, "Decrease", "v.", "减少",
        "To become smaller or lower; synonyms: drop, fall, decline.",
        "变小或变低；同义词：drop, fall, decline。",
        "The BOD level decreased significantly after treatment.", "处理后，BOD水平显著下降。",
    ),
    (
        "7.3", 341, "Stay the same", "phr.", "保持不变",
        "To remain stable; synonyms: remain stable, plateau.",
        "保持稳定；同义词：remain stable, plateau。",
        "The turbidity remained stable at 2 NTU.", "浊度保持在2 NTU。",
    ),
    (
        "7.3", 341, "Change", "v.", "变化",
        "To become different; synonym: fluctuate.",
        "变得不同；同义词：fluctuate（波动）。", "", "",
    ),
    (
        "7.3", 348, "Suggests", "v.", "表明；暗示",
        "A hedging verb used to show a possible conclusion rather than a certainty.",
        "模糊限制动词，表示可能的结论而非确定结论。",
        "This suggests that the filter works well.", "这表明该过滤器效果很好。",
    ),
    (
        "7.3", 348, "Indicates", "v.", "指出",
        "A hedging verb used to point to evidence or meaning.",
        "模糊限制动词，用于指出证据或含义。",
        "The data indicates a problem.", "数据指出（存在）一个问题。",
    ),
    (
        "7.3", 348, "May / Might", "modal v.", "可能",
        "Modal verbs used to express possibility.",
        "表示可能性的情态动词。",
        "This may be caused by temperature.", "这可能是由温度引起的。",
    ),
    (
        "7.3", 349, "Could", "modal v.", "可能；可以",
        "A modal verb used for possibility or capability.",
        "表示可能性或能力的情态动词。",
        "The higher biomass could be explained by hydrological conditions.", "较高的生物量可以用水文条件来解释。",
    ),
    (
        "7.3", 349, "Relatively", "adv.", "相对地",
        "In relation to something else; often used to soften a claim.",
        "相对于其他事物；常用于弱化断言。",
        "The relatively low carbon/nitrogen ratio was not in favor of denitrification.",
        "相对较低的碳氮比不利于反硝化。",
    ),
    (
        "7.3", 359, "Abstract", "n.", "摘要",
        "A short summary of the paper (150–250 words); it contains no abbreviations or citations.",
        "论文的简短总结（150–250词），不含缩写或引用。", "", "",
    ),
    (
        "7.3", 360, "Background", "n.", "背景",
        "The part of an abstract that answers: Why is this important?",
        "摘要中回答“为什么这很重要？”的部分。", "", "",
    ),
    (
        "7.3", 360, "Conclusion", "n.", "结论",
        "The part of an abstract that answers: What does it mean?",
        "摘要中回答“这意味着什么？”的部分。", "", "",
    ),
    (
        "7.3", 365, "Hanging indent", "n.", "悬挂缩进",
        "A reference-list format in which the first line starts at the margin and following lines are indented.",
        "参考文献格式：首行顶格，后续行缩进。", "", "",
    ),
]

# (section, page, term, pos, Chinese, example_en, example_zh)
PHRASES = [
    # 1.3
    ("1.3", 54, "Water use and management", "phr.", "水资源利用与管理", "", ""),
    ("1.3", 54, "Influencing factors of hydrological cycle", "phr.", "水文循环的影响因素", "", ""),
    # 3.3
    ("3.3", 159, "Differentiated standards for various water use", "phr.", "针对不同用途的差异化标准", "", ""),
    # 3.4
    ("3.4", 166, "Sampling, analysis, and data interpretation", "phr.", "采样、分析与数据解释", "", ""),
    # 4.1
    ("4.1", 182, "Conventional five-stage treatment train", "phr.", "常规五阶段处理流程", "", ""),
    # 7.1
    ("7.1", 311, "Top (Broad)", "phr.", "顶部（宽泛背景）", "", ""),
    ("7.1", 311, "Middle (Previous Research)", "phr.", "中间（前人研究）", "", ""),
    ("7.1", 311, "Bottom (The Gap)", "phr.", "底部（研究差距）", "", ""),
    # 7.3
    ("7.2", 321, "However", "adv.", "然而；用于展示差距或对比", "", ""),
    ("7.2", 321, "Although / Though", "conj.", "虽然；让步", "", ""),
    ("7.2", 321, "Despite / In spite of", "prep.", "尽管；用于名词前的让步", "", ""),
    ("7.2", 321, "Whereas", "conj.", "而；直接对比", "", ""),
    ("7.2", 321, "In contrast", "phr.", "相比之下；明确的比较", "", ""),
    ("7.3", 331, "First / Then / Next / Finally", "phr.", "首先／然后／接下来／最后", "", ""),
    ("7.3", 332, "Subsequently", "adv.", "随后", "", ""),
    ("7.3", 332, "Afterward", "adv.", "之后", "", ""),
    ("7.3", 332, "Prior to", "prep.", "在……之前", "", ""),
    ("7.3", 342, "As shown in the table", "phr.", "如表所示", "", ""),
    ("7.3", 342, "decreased significantly from X to Y", "phr.", "从X显著下降到Y", "", ""),
    ("7.3", 342, "dropped from X to Y", "phr.", "从X下降到Y", "", ""),
    ("7.3", 341, "remained stable at X", "phr.", "保持在X稳定", "", ""),
    ("7.3", 348, "This suggests that ...", "phr.", "这表明……", "This suggests that the filter works well.", "这表明该过滤器效果很好。"),
    ("7.3", 348, "The data indicates ...", "phr.", "数据表明……", "The data indicates a problem.", "数据指出（存在）一个问题。"),
    ("7.3", 349, "could be explained by", "phr.", "可以由……解释", "The higher biomass could be explained by hydrological conditions.", "较高的生物量可以用水文条件来解释。"),
]


def section_info(page: int) -> tuple[int, str, str]:
    for chapter, section, title, start, end in SECTION_BY_PAGE:
        if start <= page <= end:
            return chapter, section, title
    raise ValueError(f"page out of range: {page}")


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def main() -> None:
    nw = json.loads(NW_PATH.read_text(encoding="utf-8"))
    nw_terms = {re.sub(r"\s+", " ", e["term"]).lower() for e in nw}
    entries: list[dict] = []
    seen: set[str] = set()

    def push(
        section: str,
        page: int,
        term: str,
        pos: str,
        zh: str,
        kind: str,
        def_en: str = "",
        def_zh: str = "",
        ex_en: str = "",
        ex_zh: str = "",
    ) -> None:
        key = term.lower()
        if key in seen:
            return
        seen.add(key)
        chapter, sec, sec_title = section_info(page)
        if page == 128 and section == "3.3":
            sec = "3.3"  # GB 3838 class table is used in the differentiated-standards lesson.
        if sec != section:
            raise ValueError(f"{term}: page {page} maps to {sec}, not {section}")
        entries.append(
            {
                "id": f"ex-{page:03d}-{len(entries) + 1:03d}",
                "term": clean(term),
                "pos": clean(pos),
                "meaning_zh": clean(zh),
                "definition_en": clean(def_en),
                "definition_zh": clean(def_zh),
                "example_en": clean(ex_en),
                "example_zh": clean(ex_zh),
                "page": page,
                "chapter": chapter,
                "section": section,
                "section_title": sec_title,
                "kind": kind,
                "overlaps_nw": key in nw_terms,
            }
        )

    # Rich records go first so that duplicate simple rows cannot discard definitions.
    for section, page, term, pos, zh, def_en, def_zh, ex_en, ex_zh in RICH_TERMS:
        push(section, page, term, pos, zh, "term", def_en, def_zh, ex_en, ex_zh)
    for section, page, term, pos, zh in SIMPLE_TERMS:
        push(section, page, term, pos, zh, "term")
    for section, page, term, pos, zh, ex_en, ex_zh in PHRASES:
        push(section, page, term, pos, zh, "phrase", "", "", ex_en, ex_zh)

    OUT_PATH.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(entries)} extra entries to {OUT_PATH}")
    overlap = [e["term"] for e in entries if e["overlaps_nw"]]
    print("overlap with NW:", len(overlap), overlap)
    for field in ("term", "meaning_zh"):
        missing = [e for e in entries if not e[field]]
        print("missing", field, len(missing))
    print("by kind:", {k: sum(1 for e in entries if e["kind"] == k) for k in ("term", "phrase")})


if __name__ == "__main__":
    main()
