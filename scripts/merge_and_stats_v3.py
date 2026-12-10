import json
from pathlib import Path
import pandas as pd

BASE_XLSX = Path("results/MASTER_BASE_v0.2.xlsx")
JSONL_PATH = Path("raw_json/tier1_cloud_deepseek.jsonl")
OUT_XLSX = Path("results/MASTER_BASE_v0.3_TIER1.xlsx")
PIVOT_XLSX = Path("results/TIER1_PIVOT_TABLES.xlsx")
STATS_MD = Path("results/TIER1_STATS_642.md")

TIER1_LABELS = {
    "D03_v3": ("Полифония / смена точек зрения (независимое кодирование v0.3)", "Exploratory Pool (κ=0.132; требует оговорки)"),
    "AE01": ("Модальность: чудесное как данность мира (Тодоров)", "Exploratory Pool (κ=0.171)"),
    "AE02": ("Модальность: необычайное / uncanny (рационализация в финале)", "Core Pool (совп. 96.7%)"),
    "AE03": ("Модальность: фантастическое колебание до конца", "Exploratory Pool"),
    "AE04": ("Новум — центральная фантастическая инновация (Сювин)", "Core Pool (κ=0.402, совп. 78.3%)"),
    "AE05": ("Когнитивное остранение (шкала 0..3, Сювин)", "Exploratory Pool (шкала 0..3)"),
    "AE06": ("Фантастика объяснена правилами / логикой мира", "Core Pool (κ=0.457, совп. 78.3%)"),
    "AE07": ("Фантастика как социальная/психологическая аллегория", "Exploratory Pool"),
    "AF01": ("Пропп: функция дарителя / волшебного помощника", "Core Pool (κ=0.431, совп. 73.3%)"),
    "AF02": ("Кэмпбелл: путь героя пройден (зов -> испытание -> возвращение)", "Core Pool (κ=0.556, совп. 86.7%)"),
    "AF03": ("Слом канона / «несостоявшийся подвиг» / отказ от квеста", "Exploratory Pool (разброс порогов)"),
    "AF04": ("Кольцевая композиция / вечное возвращение", "Core Pool (совп. 93.3%)"),
    "AG01": ("Толкин: эвкатастрофа (внезапное светлое спасение)", "Core Pool (κ=0.565, совп. 93.3%)"),
    "AG02": ("Толкин: анти-утешение / дисфорическое фэнтези", "Core Pool (κ=0.834, совп. 91.7%)"),
    "AG03": ("Толкин: Recovery (возвращение в реальность с новым зрением)", "Exploratory Pool"),
    "AH01": ("Постмодернистская пародия / ирония над жанровым каноном", "Core Pool (κ=0.792 / совп. 95.0%)"),
    "AH02": ("Интертекстуальность (явные отсылки к текстам и мифам)", "Exploratory Pool"),
    "AH03": ("Новая искренность / метамодерн (без дистанцирующей иронии)", "Exploratory Pool (совп. 73.3%)"),
    "AH04": ("Остранение обыденного (Шкловский)", "Exploratory Pool"),
    "AI00": ("Этика: нет этического конфликта (slice of life / зарисовка)", "Core Pool (κ=0.700 / совп. 90.0%)"),
    "AI01": ("Этика: разрешение конфликта через прямое насилие", "Core Pool (совп. 90.0%)"),
    "AI02": ("Этика: разрешение через хитрость, сделку, договор или обман", "Core Pool (совп. 90.0%)"),
    "AI03": ("Этика: разрешение через самопожертвование героя", "Exploratory Pool"),
    "AI04": ("Этика: разрешение через эмпатию, прощение, принятие иного", "Exploratory Pool"),
    "AI05": ("Этика: тупик / нерешённый экзистенциальный конфликт", "Exploratory Pool"),
    "AJ01": ("Субъектность: антропоцентризм (человек — центр мира)", "Core Pool (совп. 86.7%)"),
    "AJ02": ("Субъектность: экоцентризм (природа/лес как активный судья)", "Core Pool (κ=0.446, совп. 90.0%)"),
    "AJ03": ("Детерминизм: фатализм / предопределённость судьбы", "Exploratory Pool"),
    "AJ04": ("Детерминизм: свобода воли (герой ломает пророчество/закон)", "Exploratory Pool")
}

df = pd.read_excel(BASE_XLSX)
records = {}
for line in JSONL_PATH.read_text(encoding="utf-8").splitlines():
    if line.strip():
        obj = json.loads(line)
        records[int(obj["ID"])] = obj

print(f"Базовая таблица: {len(df)} строк | Загружено оценок Tier 1: {len(records)} строк")

new_cols = {k: [] for k in TIER1_LABELS}
rationales = []

for _, row in df.iterrows():
    uid = int(row["ID"])
    rec = records.get(uid)
    if not rec:
        for k in TIER1_LABELS:
            new_cols[k].append("NA")
        rationales.append("NA")
        continue
    scores = rec.get("scores", {})
    for k in TIER1_LABELS:
        raw_k = "D03" if k == "D03_v3" else k
        val = int(scores.get(raw_k, 0))
        if raw_k == "AE05":
            val = max(0, min(3, val))
        else:
            val = max(0, min(1, val))
        new_cols[k].append(val)
    rationales.append(rec.get("rationale", ""))

for k, vals in new_cols.items():
    df[k] = vals
df["Tier1_обоснование"] = rationales

# Лист CHANGELOG по §7 протокола
changelog_df = pd.DataFrame([
    {"Переменная": "D03 -> D03_v3", "Версия_v0.2": "0% (0/642) из-за эксклюзивной операционализации с D01/D02", "Версия_v0.3": f"{sum(x==1 for x in new_cols['D03_v3'])/len(df)*100:.1f}% ({sum(x==1 for x in new_cols['D03_v3'])}/642) при независимом кодировании", "Причина": "Исправление §6 CODEBOOK v0.3_EXTENDED"}
])

with pd.ExcelWriter(OUT_XLSX) as writer:
    df.to_excel(writer, sheet_name="MASTER_BASE_v0.3_TIER1", index=False)
    changelog_df.to_excel(writer, sheet_name="CHANGELOG", index=False)

# Сводная статистика по 642 рассказам
valid_df = df[df["AE01"] != "NA"].copy()
tot = len(valid_df)
rows = []
for code, (name, pool) in TIER1_LABELS.items():
    s = valid_df[code].astype(int)
    if code == "AE05":
        c1 = int((s >= 1).sum())
        c2 = int((s >= 2).sum())
        c3 = int((s == 3).sum())
        rows.append({"Код": code, "Показатель": name, "Пул_валидации": pool, "Наличие_(>=1)_шт": c1, "Наличие_(>=1)_%": round(c1/tot*100, 1), "Значимо_(>=2)_%": round(c2/tot*100, 1), "Доминанта_(=3)_%": round(c3/tot*100, 1)})
    else:
        c1 = int((s >= 1).sum())
        rows.append({"Код": code, "Показатель": name, "Пул_валидации": pool, "Наличие_(>=1)_шт": c1, "Наличие_(>=1)_%": round(c1/tot*100, 1), "Значимо_(>=2)_%": round(c1/tot*100, 1), "Доминанта_(=3)_%": "-"})

stats_df = pd.DataFrame(rows)

# Сводка по площадкам
plat_df = pd.DataFrame({"Платформа": valid_df["Платформа"]})
for code, (name, _) in TIER1_LABELS.items():
    thresh = 2 if code == "AE05" else 1
    plat_df[f"{code} ({name})"] = (valid_df[code].astype(int) >= thresh).astype(int)
plat_pivot = (plat_df.groupby("Платформа").mean() * 100).round(1).T

with pd.ExcelWriter(PIVOT_XLSX) as writer:
    stats_df.to_excel(writer, sheet_name="Tier1_642_общая", index=False)
    plat_pivot.to_excel(writer, sheet_name="Tier1_по_площадкам_%")

md_out = [
    f"# Нарратологический срез русскоязычного фэнтези 2026 года: Tier 1 ({tot} рассказов)\n",
    "> **Примечание по валидации:** Показатели разделены на **Core Pool** (высокая межмодельная согласованность на пилоте из 60 текстов) и **Exploratory Pool** (интерпретационные категории, требующие оговорки о границах разметки).\n",
    stats_df.to_markdown(index=False)
]
STATS_MD.write_text("\n".join(md_out), encoding="utf-8")

print("\n=== ИТОГОВАЯ НАРРАТОЛОГИЧЕСКАЯ СВОДКА (642 РАССКАЗА) ===\n")
print(stats_df[["Код", "Показатель", "Наличие_(>=1)_шт", "Наличие_(>=1)_%", "Пул_валидации"]].to_string(index=False))
