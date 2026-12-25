from pathlib import Path

p = Path("lib/api.ts")
s = p.read_text(encoding="utf-8")

# إصلاح fetchQuestions
old_fq = "export async function fetchQuestions(subject: string, limit: 5 | 10 | 20): Promise<QuestionItem[]> {"
new_fq = 'export async function fetchQuestions(subject: string, limit: 5 | 10 | 20, difficulty: string = "medium"): Promise<QuestionItem[]> {'
if old_fq in s:
    s = s.replace(old_fq, new_fq, 1)
    print("OK: fetchQuestions signature fixed")
else:
    print("WARN: fetchQuestions signature not matched")

# إصلاح buildMatchWsUrl
old_ws = "export async function buildMatchWsUrl(subject: string, count: 5 | 10 | 20): Promise<string> {"
new_ws = 'export async function buildMatchWsUrl(subject: string, count: 5 | 10 | 20, difficulty: string = "medium"): Promise<string> {'
if old_ws in s:
    s = s.replace(old_ws, new_ws, 1)
    print("OK: buildMatchWsUrl signature fixed")
else:
    print("WARN: buildMatchWsUrl signature not matched")

p.write_text(s, encoding="utf-8")
