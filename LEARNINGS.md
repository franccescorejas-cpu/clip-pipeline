# Learnings from reference reels

Source: 4 reels sent on 2026-11-27, all in the "make money with AI" niche.
Method: frames sampled every 0.25s for the first 3s and every 3s after, plus scene-cut detection.
Audio was not transcribed, because speech models can't be downloaded in this environment. On-screen captions were read from the frames instead.

## What each reel sells
| Reel | Length | Method shown | Money claim | Call to action |
|---|---|---|---|---|
| e0393946 | 47s | Clip a MrBeast video with an AI tool, then post it as a Short | 7.8M views, 3,000 subs, ~$951 shown in analytics | "just comment ..." for a free guide |
| 79c2ccd3 | 78s | A multi-agent pipeline that researches, scripts, generates and posts Instagram content | "$10,000/month" | "Comment ... I'll send you the agent" |
| b4eebae6 | 90s | AI coloring books on Amazon KDP (Claude + an image MCP + Canva) | "$30K last month", "$119,880" for one book | "Comment MCP for the free setup guide" |
| 7ddfe05d | 45s | Copy a kids' show transcript, then generate AI kids' videos | "$14,562 in 46 seconds" | "Post your video and monetize" |

Two different creators promote the same AI tool with the same connector screen, so these are likely sponsored or affiliate posts. Their income probably comes mostly from the sponsorship and the comment-for-guide funnel, not from the method they show.

## Format patterns (all 4 reels)
1. **A money headline bar at the top** stays on screen for the whole reel: "STEAL MY $10,000/MONTH ...", "Making $14,562 in 46 seconds".
2. **Captions one or two words at a time**, centered, in yellow or white bold with a highlighted keyword.
3. **A countdown or stopwatch gimmick** ("in one minute"), with a timer overlay that creates urgency (2 of 4 reels).
4. **A split screen:** face on top, screen recording below. The proof comes from real dashboards and analytics.
5. **The hook names a number and a speed within the first second.** No intro.
6. **A visual change every 3–6 seconds** (cut, zoom or new screen).
7. **The ending call to action is "comment X"**, which boosts engagement and feeds DM automation.
8. **Length is 45–90 seconds.** That's longer than streamer clips, because these are tutorials.

## The pipeline worth copying (reel 79c2ccd3)
1. 6am: a research agent scans the last 30 posts from 10 niche accounts.
2. It finds outliers, meaning posts with 10 times or more the account's normal views.
3. A hook agent breaks down why each outlier worked and saves the hooks to a hook bank.
4. A strategy agent picks today's angle, and a script agent writes it using a proven hook.
5. A fact-check agent checks the claims.
6. It chooses a visual style, generates the video, checks the frames, and makes the cover and caption.
7. It sends a phone notification. You tap Approve, and it posts at 7pm to Instagram, TikTok and YouTube Shorts.
8. A reply agent DMs the guide to anyone who comments the keyword.
9. 3 days later, an analytics agent records views, shares and saves.
10. A lesson agent compares each post with the account's normal performance and writes a lesson, for example "question hooks beat list hooks". Those lessons feed the next day's strategy.

## Applied to our clipping pipeline
- Add **outlier research:** find which clips of the target streamer get 10 times their normal views, and learn hooks from those.
- Add a **phone approval step** and **scheduled posting** to all three platforms.
- Add the **3-day analytics → lessons → next selection** loop. This is how the pipeline improves over time.
- Captions: one or two words at a time, bold, with a keyword highlighted. The hook goes in a persistent top bar.

## Risks seen in these methods
- Reposting MrBeast or other creators' videos without a paid campaign or permission risks copyright strikes and being denied monetization as reused content.
- AI kids' content: YouTube's inauthentic-content policy and the rules for made-for-kids videos limit how much it earns. This category is being cracked down on.
- The income claims can't be verified and are probably inflated as part of the sales funnel.

---

# Batch 2: 5 TikToks (2026-11-27)

| TikTok | Length | What it is | Notes |
|---|---|---|---|
| 0cf1beb7 | 43s | "YT + CLAUDE = 10K/Month": add the Flashloop.ai MCP to Claude and make kids' YouTube Shorts | Likely another sponsored MCP tool. Bold word-by-word captions with a highlighted keyword, plus a persistent title bar. |
| 81389407 | 22s | Claude + OpenArt: a script, then an animated kids' short (cute bear character) | Opens with a "$30,000.67 estimated revenue" screenshot as proof, then numbered steps. Likely sponsored. |
| fe85c958 | 70s | "Top 5 Claude Code plugins" list | Educational and tech-focused, not about money. The format is a numbered list with "#1–#5" title cards and B-roll. |
| db33d0d9 | 66s | Build-in-public "Day 3": an AI-agent "town" (a game-style dashboard) running a **what-if simulation** channel | **The most valuable one.** |
| baeccfc2 | 66s | The same series, "Day 2": goal of "$1,000 in 30 days" | The episodic hook makes people follow ("FOLLOW FOR DAY 3"). |

## Key findings
1. **Every money tutorial is selling a tool.** Everygen, Flashloop and OpenArt all promote the same thing: AI tool + Claude = kids' Shorts. The real business is being paid to promote AI tools, not the kids' videos. Kids' AI Shorts are now oversaturated (3 of 9 reels) and are a target of YouTube's demonetization.
2. **The "what if" channel in db33d0d9 is made with code, not AI video.** It uses low-poly 3D **simulations** with a live speed readout ("SIM #022: What if you ran 1 km/h faster every second?"), a speed overlay in km/h and mph, a rule card ("Rule: air can't touch you"), and real-world comparison checkpoints ("A cheetah: ~100 km/h").
   - Real numbers from their dashboard: 46,257 views across **76 videos**, about 600 per video on average. The best ones were "Moon 1km closer every second" (11.1k) and the runner (10.7k), followed by oxygen −1% (2.2k) and commute straight up (2.0k).
   - **Lesson:** "X escalates every second" with a visible counter outperforms other premises. Titles that mention space or the body win.
   - **We can make this format entirely with code** (Three.js in headless Chromium → frames → ffmpeg). That means no Everygen credits, it's original, and it's not AI slop, so it's much safer under the inauthentic-content policy.
3. **Build-in-public series work as a hook:** "Day N", a public goal ($1,000 in 30 days), a visual control room, and "comment AI" plus "follow for day N+1".

## Decisions
- "What if" channel: use **code-rendered physics simulations** with an escalating-premise template and a live HUD. Don't use AI video.
- Avoid AI kids' Shorts.
- Optional: document our own build as a "Day N" series.
