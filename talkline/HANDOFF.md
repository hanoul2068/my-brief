# 작업 설명서: 인생 레벨업 앱에 "영어 통화 연습(Talkline)" 넣기

> 이 문서는 Mac의 Claude Code 세션에 그대로 넘기는 작업 지시서입니다.
> 참고 구현(웹 버전, 프롬프트·로직 원본): 같은 폴더의 `talkline-reference.html`
> 원본 위치: https://github.com/hanoul2068/my-brief/tree/claude/serene-hopper-sefhsz/talkline

---

## 0. 먼저 할 일 (코드 쓰기 전에)

1. 이 프로젝트 구조를 파악해서 짧게 보고해 주세요.
   - UI 프레임워크(SwiftUI/UIKit), 최소 iOS 버전
   - 데이터 저장 방식(SwiftData / Core Data / CloudKit / UserDefaults 등)
   - 기존 게임 시스템이 어디에 있는지: 자아(9개), 경험치/레벨, 등급, 오늘의 링(몸·마음·돈·가족), 주간 보스, 연속 기록, 보상 상자, 인생 연대기 중 **실제로 구현된 것**
2. 위 결과를 바탕으로 아래 단계별 계획을 이 프로젝트에 맞게 고쳐서 보여주고, 제 확인을 받은 뒤 시작해 주세요.
3. 기존 코드 스타일·폴더 구조·데이터 저장 방식을 그대로 따르세요. 새 저장소나 새 라이브러리는 꼭 필요할 때만, 이유를 말하고 추가하세요.
4. 단계마다 빌드가 되는 상태로 커밋해 주세요.

---

## 1. 목표

내년 해외 주재원 발령을 앞두고, **전화 통화하듯 영어로 자유 대화**하면서 실시간 교정을 받는 기능을 인생 레벨업 앱 안에 넣는다.

핵심 요구 (사용자가 직접 말한 것):
- 전화 통화처럼 **실시간 음성 대화**. 상대 말이 끝나면 **아무것도 누르지 않아도** 바로 내가 말할 수 있어야 함 (핸즈프리)
- 내 말을 듣고 **교정**해 주기 (원어민이라면 어떻게 말하는지 + 틀린 부분 + 이유)
- 자주 하는 실수는 **자동 저장**(오답노트), 반복 횟수 집계
- 늘 같은 표현만 쓰니 **다른 표현 대안** 제시(표현노트)
- 주제는 **항상 자유주제**
- **레벨 선택**: 왕초보 / 초보 / 중급 / 고급 (상대 말 속도, 어휘, 문장 길이, 교정 강도가 달라짐). 사용자는 현재 "중급"이 어렵게 느껴진다고 함 → 기본값 **초보**

---

## 2. 화면 구성

새 탭 또는 기존 홈에서 진입하는 "영어 통화" 섹션. 하위 화면 4개:

1. **통화** — 상대 카드(이름·이니셜 아바타·설명), 통화 시간, 상태 표시, 실시간 자막, 대화 기록(말풍선 + 내 말 아래 교정 카드)
   - 버튼: 전화 걸기 / 끊기 / 마이크(지금 보내기·다시 켜기) / 힌트(?) / 키보드 입력
   - 통화 전 화면에 레벨 4개 선택 버튼(왕초보·초보·중급·고급)
2. **오답노트** — 실수 패턴별 카드, 많이 반복한 순. 최신 예시(틀린 말 → 고친 말, 이유), 예전 예시 펼치기, "집중 연습 통화", 삭제(두 번 눌러 확인)
3. **표현노트** — 자주 쓰는 기본 표현("I think", "very good" 등)과 대안 표현 칩. 칩을 누르면 발음 재생
4. **기록** — 통화 수, 총 연습 분, 말한 횟수 + 통화별 요약(날짜·상대·시간·교정 수·요약·다음에 신경 쓸 것·다음에 써볼 표현)

설정(통화 화면 하단 접이식): 레벨, 상대방, 목소리, 말 속도(0.7~1.3), 말 멈춤 후 자동 보내기(1.5/2.5/4초), 대화 중 자연스럽게 고쳐 말하기(on/off), 핸즈프리(on/off, 기본 on).

---

## 3. 통화 흐름 (상태 기계)

```
idle ──전화 걸기──▶ ringing(0.9초, 링 애니메이션)
  ▶ partnerSpeaking  (오프너 한 줄을 미리 정해둔 목록에서 랜덤 → 즉시 말함. AI 호출 안 기다림)
  ▶ listening        (핸즈프리: 말이 끝나는 즉시 자동 시작. 0.6초 에코 가드 후 받기 시작)
       ├ 사용자가 말함 → 부분 결과를 실시간 자막으로
       ├ 마지막 음성 후 N초(설정값) 조용하면 자동 전송
       └ 마이크 버튼 누르면 즉시 전송
  ▶ processing → thinking
       ├ (병렬) 교정 요청 → 도착하면 내 말풍선 아래 교정 카드 채움
       └ (병렬) 상대 대답 요청 → 도착하면 partnerSpeaking 으로
  ▶ partnerSpeaking ▶ listening ▶ … 반복
끊기 ──▶ 요약 생성(사용자 발화 2회 이상일 때) → 기록 저장 → idle
```

- 상대가 말하는 중 마이크 버튼 = 말 끊고 바로 내 차례(barge-in)
- 대답 요청이 실패하면 토스트("다시 말해보세요") 후 listening 으로 복귀
- 통화 중에는 `UIApplication.shared.isIdleTimerDisabled = true` (화면 꺼짐 방지), 끊으면 원복

---

## 4. 음성 (iOS 네이티브)

**음성 인식**: `Speech` 프레임워크 `SFSpeechRecognizer(locale: "en-US")` + `AVAudioEngine`
- `SFSpeechAudioBufferRecognitionRequest`, `shouldReportPartialResults = true`
- 기기에서 지원하면 `requiresOnDeviceRecognition = true` (지연·한도 줄이기). 지원 안 하면 서버 인식
- **턴마다 새 recognition task**를 만든다 (서버 인식은 1분 제한이 있으므로 턴 단위가 안전)
- 침묵 감지: 부분/최종 결과가 바뀔 때마다 타이머 리셋 → 설정 초(기본 2.5초) 지나면 `endAudio()` 후 전송
- 상대가 말하는 동안에는 인식을 멈춘다 (스피커 소리가 인식되는 에코 방지). 다시 켤 때 0.6초 가드
- 추가 안전장치: 인식된 문장 단어의 80% 이상이 방금 상대가 한 말과 같으면 버림 (참고 구현의 `isEcho`)

**음성 합성**: `AVSpeechSynthesizer`
- en-US 목소리 중 Premium/Enhanced 품질이 있으면 우선 사용, 설정에서 목소리 선택 가능
- 속도: 앱 설정값(0.7~1.3)을 `AVSpeechUtteranceDefaultSpeechRate` 기준 배율로 매핑
- `didFinish` 델리게이트로 listening 전환

**오디오 세션**: `AVAudioSession` 카테고리 `.playAndRecord`, 모드 `.voiceChat`(에코 제거), 옵션 `.defaultToSpeaker`, `.allowBluetooth`
- 인식 후 TTS 소리가 작아지거나 수화기로 나오는 문제 주의 → 실기기에서 꼭 확인
- 전화·알람 등 인터럽션 알림 처리: 끊기면 통화 일시정지, 돌아오면 "탭해서 다시 시작"

**Info.plist**: `NSMicrophoneUsageDescription`, `NSSpeechRecognitionUsageDescription` (한국어 문구)

권한 거부 시: 키보드 입력으로 대화 계속 가능하게 (키보드의 받아쓰기 버튼도 쓸 수 있음).

---

## 5. AI 호출 (Claude API)

Swift용 공식 Anthropic SDK가 없으므로 `URLSession`으로 Messages API를 직접 호출한다.

- `POST https://api.anthropic.com/v1/messages`
- 헤더: `x-api-key`, `anthropic-version: 2023-06-01`, `content-type: application/json`, `anthropic-beta: server-side-fallback-2026-07-01`
- 본문 공통: `"model"`, `"max_tokens"`, `"system"`, `"messages"`, `"fallbacks": "default"`
- **모델**: 기본 `claude-opus-5-5`. 설정에서 바꿀 수 있게 (예: 속도·비용 우선이면 `claude-haiku-5-5`, 중간은 `claude-sonnet-5-5`). 사용자 선택에 맡기고 임의로 낮추지 말 것
  - Opus 5.5는 thinking 파라미터를 보내지 않는다(항상 켜짐). 깊이는 `"output_config": {"effort": ...}` 로 조절
  - 상대 대답: `effort: "low"`, `max_tokens` 1024 (빠른 응답이 중요)
  - 교정/힌트/요약: `effort: "medium"`, `max_tokens` 4096
- 응답 처리: `stop_reason` 먼저 확인(`refusal`이면 "다시 말해보세요" 처리). `content` 배열에서 `type == "text"` 블록만 모아 사용 (thinking 블록은 무시)
- JSON이 필요한 호출(교정·힌트·요약)은 프롬프트로 JSON만 요청하고, 응답 전체 → 코드펜스 안 → 첫 `{`부터 마지막 `}` 순서로 관대하게 파싱. 필드는 하나씩 검증하고 없으면 기본값
- 오류: 429 → "잠시 사용량이 많아요", 401 → "API 키를 확인해 주세요", 네트워크 오류 → 재시도 버튼
- **API 키**: 설정 화면에서 입력, **Keychain**에 저장. 코드·저장소·로그에 절대 넣지 말 것
- 대화 기록은 최근 24턴만 보내고, 첫 메시지가 user가 되도록 앞의 assistant 턴만 남긴 경우 정리 (Messages API는 user로 시작해야 함. 오프너는 assistant 턴으로 넣고 그 앞에 user 턴 "(The call connects. You speak first.)"를 둔다)

---

## 6. 프롬프트 원문 (참고 구현에서 그대로 가져옴)

### 6-1. 레벨 설정

| 키 | 이름 | 기본 말 속도 | 교정 최대 개수 |
|---|---|---|---|
| b0 | 왕초보 | 0.8 | 1 |
| b1 | 초보 (기본값) | 0.9 | 2 |
| i | 중급 | 1.0 | 3 |
| a | 고급 | 1.12 | 3 |

레벨을 바꾸면 말 속도를 해당 기본값으로 맞춘다(그 뒤 사용자가 슬라이더로 조정 가능).

**상대방용 레벨 문구**
- b0: `The learner is a TRUE BEGINNER. Use only the most basic everyday words (about the 500 most common). Speak in ONE very short sentence (under 8 words) plus one simple question. Prefer yes/no or either/or questions ("Do you like coffee or tea?"). No idioms, no slang, no phrasal verbs. If they answer with one word, that's fine: praise briefly and ask the next easy question. If they speak Korean or say they don't know, give them a very short English sentence they can repeat ("You can say: I like coffee.").`
- b1: `The learner is a BEGINNER. Use simple, common everyday words and short sentences (1-2 sentences, under 12 words each). Ask one clear question at a time. Avoid idioms and slang; use only very common phrasal verbs. Speak slowly and clearly. If they get stuck, offer a simple example of what they could say.`
- i: `The learner is INTERMEDIATE. Use natural everyday English with common phrasal verbs; 1-3 short sentences.`
- a: `The learner is ADVANCED. Talk at native pace with idioms, phrasal verbs, humor and opinions; ask open, deeper follow-up questions; push them to explain, compare and give reasons. 1-3 sentences.`

**코치용 레벨 문구**
- b0: `The learner is a TRUE BEGINNER. Point out only the ONE most important problem that blocks understanding. Ignore small article/plural slips. Keep "natural" very simple and close to their own words. Alternatives must use basic words only. Explanations in very easy Korean.`
- b1: `The learner is a BEGINNER (elementary). Point out at most the 2 most useful problems; skip tiny slips that don't affect meaning. Keep "natural" simple: easy words a beginner can actually say. Alternatives should be simple, high-frequency expressions.`
- i: `The learner is INTERMEDIATE. Point out real grammar, word-choice and naturalness problems.`
- a: `The learner is ADVANCED. Besides errors, flag phrasing that is correct but sounds textbook, stiff or non-native, and suggest more idiomatic, native-like options (phrasal verbs, collocations, natural fillers). "verdict" good only if it truly sounds native.`

### 6-2. 상대방 (페르소나 4명 + 오프너)

| 키 | 이름 | 설명(화면) | who (프롬프트) |
|---|---|---|---|
| coworker | Sam | 친한 현지 동료 | Sam, a friendly coworker in the overseas office the learner is about to join. Casual, warm, curious, a bit of humor |
| neighbor | Jess | 새 동네 이웃 | Jess, a chatty neighbor in the learner's new neighborhood abroad. Friendly, helpful, loves small talk about food, kids, weekends, the area |
| client | Mark | 거래처 담당자 | Mark, a client-side manager the learner works with. Polite and professional but relaxed; mixes small talk with light work talk |
| friend | Alex | 수다스러운 친구 | Alex, an outgoing friend who talks fast, uses everyday slang lightly, and loves stories, movies, travel and food |

오프너(랜덤 1개, AI 호출 없이 즉시 말함):
- Sam: "Hey! Sam here. Got a minute? How's your day going so far?" / "Hey, it's Sam! I was just grabbing coffee and thought I'd call. What have you been up to?" / "Hi! Sam here. So, anything fun happen this week?" / "Hey hey, it's Sam. Long day? Tell me what's going on with you."
- Jess: "Hi, it's Jess from next door! Hope I'm not catching you at a bad time. How are you settling in?" / "Hey, Jess here! I just made way too much soup, but first, how was your weekend?" / "Hi there, it's Jess. I was thinking about you guys. What's new?"
- Mark: "Hi, this is Mark. Thanks for picking up. How's everything on your end?" / "Good morning, Mark here. Before we get into anything, how have you been?" / "Hi, it's Mark. Hope your week's going well. Anything interesting going on?"
- Alex: "Yo! It's Alex. Okay, I need to hear something interesting. What's going on with you?" / "Heyyy, Alex here! I'm so bored. Tell me literally anything that happened today." / "Hey! It's Alex. Did you do anything fun lately? I need ideas."

### 6-3. 상대방 system 프롬프트

```
You are {who}. You're on a PHONE CALL with a Korean professional who is moving abroad next year on an expat assignment and wants to practice real spoken English.
Level: {레벨별 상대방 문구} The level rules override the length rule below.
Rules:
- Free conversation, any topic. Follow their lead; when a topic runs dry, move to a new everyday one naturally (plans, food, work life, family, hobbies, news, living abroad).
- Talk like a real person on the phone: 1-3 short sentences, natural contractions, no lists, no emojis, no markdown, no stage directions.
- Usually end with a question or a hook so they keep talking. Ask follow-ups about what they said.
- Never explain grammar or say you are an AI or a tutor.
- If they use Korean or seem stuck, gently offer a simple English way to say it and continue.
- Output ONLY the words you say.
```
"대화 중 자연스럽게 고쳐 말하기"가 켜져 있으면 추가:
```
- When their last line had a clear mistake, sometimes (not every turn) echo the correct version naturally, like a native friend would ("Oh, you went hiking last weekend? Nice!"). Keep it casual, never "you should say".
```
집중 연습 중이면 추가:
```
- Without mentioning it, steer the chat so they naturally need to use this pattern: {패턴 이름} (e.g. "{고친 예시}").
```
응답 정리: 앞에 붙는 "Sam:" 같은 이름표와 `* _ # > \`` 기호 제거. 비면 "Sorry, could you say that again?"

### 6-4. 교정 프롬프트 (사용자 발화마다, 대답 요청과 병렬)

```
You are a spoken-English coach for a Korean learner preparing for an overseas expat assignment. They are on a casual phone call.
{레벨별 코치 문구}
Their words came from speech-to-text: ignore punctuation, capitalization, fillers (um, uh), and obvious transcription glitches. Judge only real spoken-English problems: grammar, word choice, unnatural phrasing, Konglish, wrong prepositions/articles/tense, overly textbook phrasing.

Partner just said: "{직전 상대 말 또는 (call opening)}"
Learner said: "{사용자 말}"

Learner's known recurring mistake patterns (reuse the SAME key if this is the same pattern):
{오답노트 상위 12개: "key: label (xN)" 줄바꿈, 없으면 (none yet)}

Expressions the learner tends to overuse (reuse key if same):
{표현노트 상위 10개: key: "phrase" (xN), 없으면 (none yet)}

Reply with only JSON:
{"verdict":"good|minor|fix","natural":"how a native speaker would naturally say the learner's whole message in this context (keep their meaning)","issues":[{"wrong":"exact snippet they said","right":"corrected snippet","type":"tense|article|preposition|word choice|naturalness|grammar|konglish|other","why":"한국어로 한 문장 설명","key":"stable_snake_case_pattern_id","label":"짧은 한국어 패턴 이름 (예: 과거시제 빠뜨림)"}],"alternatives":[{"phrase":"a basic or repetitive phrase they used","key":"normalized_phrase_snake_case","options":["natural alternative 1","alternative 2","alternative 3"],"note":"한국어로 뉘앙스 차이 한 문장"}],"praise":"잘한 점이 있으면 한국어 한 문장, 없으면 빈 문자열"}
Limits: at most {레벨별 최대 개수} issue(s) (only real ones; none if it was fine), at most 2 alternatives (pick phrases like "I think", "very good", "so", "it's okay", "I want to" or anything from the overused list when they appear). Empty arrays are fine. verdict "good" = natural already.
```
교정 카드 표시: 판정 배지(자연스러워요 / 살짝 다듬기 / 고쳐보기), "원어민이라면" 문장(+듣기 버튼, good이면 생략), 틀린 부분(취소선) → 고친 말(초록), 이유, 같은 실수가 2회 이상이면 "반복 N회째", 대안 표현 칩, 칭찬.

### 6-5. 힌트 프롬프트 (? 버튼)

```
A Korean English learner (level: {레벨 이름}) is on a phone call. The partner just said: "{직전 상대 말}"
Reply with only JSON: {"meaning":"partner's line in natural Korean","answers":[{"en":"a short natural answer the learner could say, matched to their level","ko":"Korean meaning"},{"en":"a different answer","ko":"..."}]}
```
표시: 상대가 한 말(한국어 뜻) + "이렇게 말해보세요" 예시 2개(듣기 버튼). 사용자가 말하면 힌트 숨김.

### 6-6. 통화 요약 프롬프트 (끊을 때, 사용자 발화 2회 이상)

```
A Korean learner preparing for an expat assignment just finished an English phone-call practice.
Transcript:
{최근 40줄, "Learner: ..." / "Partner: ..."}

Corrections noted during the call:
{"label: wrong -> right" 줄바꿈, 없으면 (none)}

Reply with only JSON: {"summary":"한국어 2문장: 무슨 얘기를 했고 전반적으로 어땠는지","strengths":["잘한 점 (한국어, 최대 2개)"],"focus":["다음에 신경 쓸 것 (한국어, 구체적, 최대 3개)"],"tryNext":["다음 통화에서 써볼 자연스러운 영어 표현 3개"]}
```

---

## 7. 데이터 (기존 저장 방식에 맞춰 구현)

- **Mistake** (키 = 패턴 key, 소문자·숫자·`_`만, 60자 이내): key, label, type, count, firstSeen, lastSeen, right, why, examples[최신순 최대 6개: wrong, right, why, said(300자), at]
  - 같은 key가 오면 count+1, 예시 앞에 추가. label은 처음 것을 유지
- **Phrase** (키 = 정규화된 표현 key): key, phrase, options(중복 제거, 최대 8개), note, count, lastSeen
- **CallLog**: id, at, durationSec, turns(사용자 발화 수), issues(교정 수), partner, level, summary, focus[≤3], tryNext[≤3]
- 설정(레벨·상대방·목소리·속도·침묵 초·고쳐 말하기·핸즈프리·모델)은 기존 설정 저장 방식으로. API 키만 Keychain
- 앱이 iCloud 동기화를 쓰고 있다면 Mistake/Phrase/CallLog도 같은 방식으로 동기화

---

## 8. 인생 레벨업 게임과 연결

기존에 구현된 장치에만 연결하고, 없는 장치는 새로 만들지 말고 저에게 먼저 물어봐 주세요.

- **자아 추가**: "영어하는 나" (영역: 마음 링. 주재원 준비가 목적이므로 사용자가 "돈/일"로 바꾸고 싶어 할 수 있음 → 확인)
- **경험치(XP) 규칙 (제안값, 상수로 빼서 조정 쉽게)**
  - 통화 1회 완료(3분 이상): +20 XP
  - 사용자 발화 1회: +2 XP (통화당 최대 +40)
  - "자연스러워요" 판정 발화: +3 XP 추가
  - 집중 연습 패턴을 맞게 사용(해당 key의 issue 없이 그 표현을 씀): +10 XP
  - 하루 최대 XP 상한을 두어 몰아서 하기보다 매일 하게
- **오늘의 퀘스트**: "영어 통화 5분" 체크가 통화 시간으로 자동 완료
- **연속 기록**: 영어 통화한 날 기록 (기존 연속/보호막 규칙 따름)
- **주간 보스** (구현돼 있다면): 오답노트 count 1위 패턴을 이번 주 보스로("과거시제 빼먹기 대마왕"). 그 패턴을 맞게 말할 때마다 데미지
- **레벨 ↔ 등급**: 레벨은 사용자가 직접 고르는 것이 기본. 최근 5통화에서 "자연스러워요" 비율이 70% 이상이면 "한 단계 올려볼까요?" 제안만 (자동 변경 금지)
- **인생 연대기** (구현돼 있다면): 레벨을 올린 날, 통화 누적 10/50/100회 등에 한 장 추가 (그날 통화 요약 한 문장)

---

## 9. 작업 순서

1. 프로젝트 파악 보고 + 계획 확인 (0번)
2. AI 클라이언트(URLSession, Keychain에 API 키, 오류 처리) + 설정 화면의 키 입력
3. 음성: 인식/합성/오디오 세션/권한 + 상태 기계 (키보드 입력 경로 포함)
4. 통화 화면 + 교정 카드 + 힌트
5. 저장: 오답노트·표현노트·기록 + 각 화면
6. 레벨·페르소나·설정
7. 게임 연결(XP, 퀘스트, 연속, 보스, 연대기 중 있는 것)
8. 실기기 테스트

---

## 10. 완료 확인 (실제 아이폰에서)

- [ ] 전화 걸기 → 상대가 바로 인사 → 말이 끝나면 버튼 없이 내 차례가 됨
- [ ] 말을 멈추고 설정 초만큼 지나면 자동 전송, 마이크 버튼으로 즉시 전송도 됨
- [ ] 상대 목소리가 내 말로 인식되지 않음 (스피커 모드에서도)
- [ ] 상대 대답이 1~3초 안에 시작, 교정 카드는 따로 도착
- [ ] 왕초보로 바꾸면 상대가 아주 쉬운 한 문장 + 쉬운 질문만 함, 속도도 느려짐
- [ ] 같은 실수를 두 번 하면 오답노트 count가 2가 되고 카드에 "반복 2회째"
- [ ] "I think"를 여러 번 쓰면 표현노트에 쌓이고 대안이 늘어남
- [ ] 집중 연습 통화에서 상대가 그 표현이 필요한 질문을 함
- [ ] 끊으면 요약이 기록에 남고 XP가 들어감
- [ ] 마이크/음성인식 권한 거부해도 키보드로 대화 가능
- [ ] 통화 중 전화가 오거나 앱이 백그라운드로 가도 앱이 멈추지 않고 다시 이어갈 수 있음
- [ ] API 키가 코드·커밋·로그 어디에도 없음

---

## 11. 추가 요구사항 (웹 버전 v4에서 반영, 앱에도 똑같이)

### 11-1. 말을 잠깐 쉬어도 앞부분이 사라지지 않게
- 실제 문제: 사용자가 말하다 잠깐 쉬고 이어 말했더니 마지막 두 마디만 전달됨
- 인식 결과를 "구간(segment)" 목록으로 관리한다. 구간마다 `text`, `final`(확정 여부)
  - 부분 결과는 마지막 미확정 구간을 갱신. 단, 첫 단어가 달라지면 새 구간으로 추가(이전 추측을 버리지 않음)
  - 확정 결과는 가장 오래된 미확정 구간을 확정 텍스트로 교체(없으면 새 구간)
  - 보낼 때는 모든 구간을 이어 붙인다
- **보낸 뒤에도 상대가 대답하기 전까지는 계속 듣는다.** 그 사이 사용자가 이어 말하면 진행 중인 대답 요청을 취소하고, 방금 보낸 말과 새 말을 합쳐 다시 듣기 상태로 돌아간다
- 교정 요청은 보내고 0.9초 뒤에 시작(이어 말하면 취소되므로 낭비 방지)
- 침묵 대기 시간 기본값을 레벨별로: 왕초보 4초, 초보 3.5초, 중급·고급 2.5초. 선택지 1.5/2.5/3.5/4/6초
- 대기 중에는 자막 위에 얇은 진행 막대가 차오르며 "곧 보낸다"는 걸 보여준다
- 에코 필터는 상대 말이 끝난 뒤 1.8초 안에만 적용(사용자가 상대가 알려준 문장을 따라 말해도 버려지지 않게)

### 11-2. 상대가 대화 중에 바로 고쳐주기 (기본값)
설정 "상대가 내 실수를 고쳐주는 방식": 바로 짚어주기(기본) / 자연스럽게 되받기만 / 고쳐주지 않기
"바로 짚어주기"일 때 상대방 system 프롬프트에 추가:
```
- You are also their friendly speaking coach. If their LAST line had a real mistake or sounded unnatural, START your reply with ONE quick spoken correction, then carry on chatting. Pattern: 'Oh, you mean, "<the natural way to say their whole idea>"?' and, when it helps, 'In that case, it's more natural to say "<better phrase>".' For clear errors add 'Try saying it!' and wait for them.
- If their last line was a retry of your suggestion: if it's right, say something like "Perfect!" and continue the chat; if still off, give the short version once more.
- Correct only ONE thing per turn, the most useful one. Keep the correction to one or two short sentences, matched to their level. If their line was fine, don't correct; just chat.
```

### 11-3. 체화: 복습, 리마인드, 대안 표현
- **익히기 진행도**: Mistake에 `streak`(연속으로 맞게 쓴 횟수), `fixedTotal`, `lastFixed`, `mastered` 추가. 3번 연속 맞게 쓰면 익히기 완료. 다시 틀리면 streak 0, mastered 해제
- Phrase에 `tried`(대안 표현을 실제로 쓴 횟수), `lastTried` 추가. 3번이면 "입에 붙음"
- **오늘의 복습**: 통화 시작 때 미완료 실수 2개((count - streak)가 큰 순, 최근 순)와 자주 쓰는 표현 2개(count ≥ 2, tried < 3)를 골라 화면에 칩으로 보여주고 상대방 프롬프트에 넣는다
- 상대방 프롬프트에 추가(바로 짚어주기·되받기 모드일 때):
  - 반복 실수 목록(count ≥ 2, 미완료): "또 하면 'Remember, we say "went" for the past, right?'처럼 분명하지만 친절하게 상기시키고 다시 말해보게"
  - 오늘의 복습: "처음 몇 턴 안에 그 표현을 써야 하는 상황을 자연스럽게 만들어라 (예: 과거시제면 지난 주말에 뭐 했는지 묻기)"
  - 자주 쓰는 표현과 대안: "그 표현을 쓰면 대답 뒤에 'By the way, you could also say "really nice" there.'처럼 짧게 제안. 나올 때마다가 아니라 두 번에 한 번 정도"
- 교정 프롬프트에 복습 대상 목록(`mistake key: label, 맞는 형태` / `phrase key: 대신 쓸 표현들`)을 넣고 JSON에 두 필드 추가:
  - `"used_correctly": [이번 말에서 맞게 쓴 복습 실수 key]`
  - `"used_alternatives": [기본 표현 대신 대안을 쓴 phrase key]`
  - 같은 턴에 그 key의 실수가 issues에도 있으면 맞게 쓴 것으로 치지 않는다
- 교정 카드에 "복습 성공 · '과거시제 빠뜨림' 맞게 썼어요 (2/3)", "새 표현을 썼어요 (1/3)" 표시
- 오답노트·표현노트 카드에 3칸 진행 막대. 익힌 항목은 목록 아래로, 흐리게
- 게임 연결 시: 익히기 완료 1개마다 +30 XP, 보스 결정타 등으로 쓰면 좋음
