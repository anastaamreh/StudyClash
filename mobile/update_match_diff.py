from pathlib import Path
import re

# ===== 1. تحديث lib/api.ts =====
api_path = Path("lib/api.ts")
api = api_path.read_text(encoding="utf-8")

# fetchQuestions
api = re.sub(
    r'export async function fetchQuestions\(\s*subject:\s*string,\s*limit:\s*number\s*\)',
    'export async function fetchQuestions(\n  subject: string,\n  limit: number,\n  difficulty: string = "medium"\n)',
    api
)
api = api.replace(
    '/questions?subject=${encodeURIComponent(subject)}&limit=${limit}',
    '/questions?subject=${encodeURIComponent(subject)}&limit=${limit}&difficulty=${encodeURIComponent(difficulty)}'
)

# startAIMatch
api = re.sub(
    r'export async function startAIMatch\(\s*subject:\s*string,\s*questionCount:\s*5\s*\|\s*10\s*\|\s*20,\s*sessionKey:\s*string\s*\)',
    'export async function startAIMatch(\n  subject: string,\n  questionCount: 5 | 10 | 20,\n  sessionKey: string,\n  difficulty: string = "medium"\n)',
    api
)
api = api.replace(
    'subject,\n      question_count: questionCount,\n      session_key: sessionKey,',
    'subject,\n      difficulty,\n      question_count: questionCount,\n      session_key: sessionKey,'
)

# buildMatchWsUrl
api = re.sub(
    r'export async function buildMatchWsUrl\(\s*subject:\s*string,\s*count:\s*number\s*\)',
    'export async function buildMatchWsUrl(\n  subject: string,\n  count: number,\n  difficulty: string = "medium"\n)',
    api
)
api = api.replace(
    '/ws/match?token=${encodeURIComponent(token)}&subject=${encodeURIComponent(subject)}&count=${count}',
    '/ws/match?token=${encodeURIComponent(token)}&subject=${encodeURIComponent(subject)}&count=${count}&difficulty=${encodeURIComponent(difficulty)}'
)

api_path.write_text(api, encoding="utf-8")
print("OK: lib/api.ts updated")

# ===== 2. تحديث app/match.tsx =====
match_path = Path("app/match.tsx")
m = match_path.read_text(encoding="utf-8")

m = m.replace(
    "    mode?: string;\n  }>();",
    "    mode?: string;\n    difficulty?: string;\n  }>();"
)
m = m.replace(
    'const mode: MatchMode = params.mode === "human" ? "human" : "ai";',
    'const mode: MatchMode = params.mode === "human" ? "human" : "ai";\n  const difficulty =\n    params.difficulty === "easy" || params.difficulty === "hard"\n      ? params.difficulty\n      : "medium";'
)
m = m.replace(
    "fetchQuestions(subject, count)",
    "fetchQuestions(subject, count, difficulty)"
)
m = m.replace(
    "Only ${list.length} questions are available for ${subject}. You need ${count}.",
    "Only ${list.length} ${difficulty} questions are available for ${subject}. You need ${count}."
)
m = m.replace(
    "startAIMatch(\n          subject,\n          count,\n          sessionKeyRef.current\n        )",
    "startAIMatch(\n          subject,\n          count,\n          sessionKeyRef.current,\n          difficulty\n        )"
)
m = m.replace(
    "buildMatchWsUrl(subject, count)",
    "buildMatchWsUrl(subject, count, difficulty)"
)
m = m.replace(
    "}, [subject, count, mode]);",
    "}, [subject, count, mode, difficulty]);"
)
m = m.replace(
    "{subject} • {count} Questions •",
    "{subject} • {difficulty.toUpperCase()} • {count} Questions •"
)

match_path.write_text(m, encoding="utf-8")
print("OK: app/match.tsx updated")
