import os, sys, json, time
from pathlib import Path
from openai import OpenAI
import pandas as pd

MODE = sys.argv[1] if len(sys.argv) > 1 else "local"
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 5

if MODE == "cloud":
    API_KEY = os.environ.get("AITUNNEL_API_KEY", "YOUR_AITUNNEL_API_KEY")
    BASE_URL = "https://aitunnel.ru"
    MODEL = "deepseek-chat"
    TAG = "cloud_deepseek"
else:
    API_KEY = "lm-studio"
    BASE_URL = "http://localhost:1234/v1"
    MODEL = "local-model"
    TAG = "local_lmstudio"

TEXTS_DIR = Path("/Users/andreyshvets/Desktop/Фундаментальные исследования/_ЧИСТЫЙ_КОРПУС/texts")
BASE_XLSX = Path("results/MASTER_BASE_v0.2.xlsx")
PILOT_IDS_FILE = Path("results/pilot_60_ids.json")

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

SYSTEM_PROMPT = """Ты — строгий академический нарратолог. Закодируй рассказ по протоколу CODEBOOK v0.3_EXTENDED (Tier 1 + D03) и верни ТОЛЬКО валидный JSON.
Правила шкалирования: все бинарные (0 или 1), кроме AE05 (0..3: 0=нет, 1=эпизод, 2=значимо, 3=доминанта). При сомнении ставь меньший балл.
Коды (29 шт):
D03 (0/1, независимо от D01/D02): смена точек зрения/фокализаторов или всеведущий взгляд извне.
AE01: чудесное как норма мира; AE02: uncanny (чудо рационализировано в финале); AE03: фантастическое колебание до конца; AE04: новум (одна отчётливая фантастическая инновация); AE05 (0..3): когнитивное остранение; AE06: фантастика объяснена правилами; AE07: фантастика как аллегория реальности.
AF01: функция дарителя/помощника; AF02: путь героя пройден (зов->испытание->возвращение с изменением, взаимоискл. с AF03); AF03: слом канона/отказ от квеста (взаимоискл. с AF02); AF04: кольцевая композиция.
AG01: эвкатастрофа (отчаяние->внезапное спасение, взаимоискл. с AG02); AG02: анти-утешение/дисфорическое фэнтези (взаимоискл. с AG01); AG03: Recovery (возвращение в реальность с изменённым зрением).
AH01: постмодернистская пародия/ирония над жанром; AH02: интертекстуальность/отсылки; AH03: новая искренность/метамодерн (без дистанцирующей иронии); AH04: остранение обыденного.
AI00: нет этического конфликта (slice of life); AI01: разрешение через насилие; AI02: через хитрость/сделку/обман; AI03: через самопожертвование; AI04: через эмпатию/прощение; AI05: тупик/неразрешённый конфликт.
AJ01: антропоцентризм; AJ02: экоцентризм (природа как субъект и судья); AJ03: фатализм; AJ04: свобода воли (ломает пророчество/закон).
Верни JSON: {"scores": {"D03": 0}, "rationale": "1 предложение обоснования"}"""

def get_pilot_ids(df):
    if PILOT_IDS_FILE.exists():
        return json.loads(PILOT_IDS_FILE.read_text(encoding="utf-8"))
    ids = []
    for _, grp in df.groupby("Платформа"):
        ids.extend(grp.sample(n=min(10, len(grp)), random_state=42)["ID"].tolist())
    ids.sort()
    PILOT_IDS_FILE.write_text(json.dumps(ids, indent=2), encoding="utf-8")
    return ids

def main():
    if MODE == "cloud" and API_KEY == "YOUR_AITUNNEL_API_KEY":
        print("Укажи ключ: export AITUNNEL_API_KEY=твой_ключ")
        sys.exit(1)
    df = pd.read_excel(BASE_XLSX)
    pilot_ids = get_pilot_ids(df)[:LIMIT]
    sub = df[df["ID"].isin(pilot_ids)]
    out_file = Path(f"raw_json/tier1_{TAG}.jsonl")
    done = {json.loads(l)["ID"] for l in out_file.read_text(encoding="utf-8").splitlines() if l.strip()} if out_file.exists() else set()
    todo = sub[~sub["ID"].isin(done)]
    print(f"Режим: {TAG} | Пилот: {len(pilot_ids)} | Осталось: {len(todo)}")
    t_start = time.time()
    with open(out_file, "a", encoding="utf-8") as f:
        for i, (_, row) in enumerate(todo.iterrows(), 1):
            p = TEXTS_DIR / row["Файл"]
            if not p.exists(): continue
            txt = p.read_text(encoding="utf-8", errors="ignore")[:28000]
            t0 = time.time()
            try:
                resp = client.chat.completions.create(
                    model=MODEL,
                    messages=[{"role":"system","content":SYSTEM_PROMPT},{"role":"user","content":f"Закодируй все 29 кодов в scores:\n\n{txt}"}],
                    temperature=0.1
                )
                raw = resp.choices[0].message.content.strip()
                if raw.startswith("```"):
                    raw = raw.split("```")[1]
                    if raw.startswith("json"): raw = raw[4:]
                data = json.loads(raw.strip())
                f.write(json.dumps({"ID":int(row["ID"]),"Платформа":row["Платформа"],"model":TAG,**data}, ensure_ascii=False)+"\n")
                f.flush()
                print(f"[{i}/{len(todo)}] ID {row["ID"]} ({row["Платформа"]}) -> {time.time()-t0:.1f} сек.")
            except Exception as e:
                print(f"[{i}/{len(todo)}] Ошибка ID {row["ID"]}: {e}")
    print(f"ГОТОВО за {time.time()-t_start:.1f} сек. -> {out_file}")

if __name__ == "__main__":
    main()
