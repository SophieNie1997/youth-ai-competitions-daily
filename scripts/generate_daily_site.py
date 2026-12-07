from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from pathlib import Path


SECTION_TITLES = [
    "今日变化提醒",
    "主表",
    "待核实线索",
    "小红书新增线索",
    "资料来源说明",
    "渠道覆盖与失败说明",
]
INTERNAL_SECTION_TITLES = {"渠道覆盖与失败说明"}
PUBLIC_SECTION_TITLES = [title for title in SECTION_TITLES if title not in INTERNAL_SECTION_TITLES]
INTERNAL_TEXT_PATTERNS = [
    r"\bopencli\b",
    r"opencli-cache",
    r"BROWSER_CONNECT",
    r"AUTH_REQUIRED",
    r"\bdaemon\b",
    r"\bcurl\b",
    r"\bdoctor\b",
    r"\blsof\b",
    r"127\.0\.0\.1",
    r"\b19825\b",
    r"latest\.(?:json|md)",
    r"自动化沙箱",
    r"登录态",
    r"预抓取",
    r"缓存(?:可用|缺失|过期|日期|结果|清单)",
    r"渠道(?:覆盖|能力|回退|仍未恢复)",
    r"渠道失败",
    r"Failed to start",
    r"Could not create symlink",
    r"无法连通本机",
    r"无法获取登录态",
    r"无.*新增.*小红书",
    r"无.*可确认.*小红书",
]
INTERNAL_TEXT_REGEXES = [re.compile(pattern, re.IGNORECASE) for pattern in INTERNAL_TEXT_PATTERNS]
PUBLIC_TEXT_REPLACEMENTS = [
    ("今天读取到的微信缓存中出现", "近期公开文章中出现"),
    ("微信缓存今天新增", "近期公开文章出现"),
    ("今天微信缓存又出现", "近期公开文章又出现"),
    ("从微信缓存与公开网页补核到", "从公开网页补核到"),
    ("微信缓存与公开网页补核到", "公开网页补核到"),
    ("今天小红书缓存新增", "近期小红书上出现"),
    ("小红书缓存新增", "小红书上出现"),
    ("微信缓存", "公开文章线索"),
    ("小红书缓存", "小红书线索"),
    ("发布时间：缓存未返回", "发布时间：待核验"),
    ("缓存未返回", "待核验"),
]


@dataclass
class Report:
    date: str
    title: str
    summary_bullets: list[str]
    archive_headline: str
    archive_summary: str
    trend_bullets: list[str]
    detail_path: str
    sections: dict[str, str]
    source_path: str


@dataclass(frozen=True)
class MarketObservation:
    category: str
    title: str
    signal: str
    detail: str
    application: str


MARKET_OBSERVATIONS = [
    MarketObservation(
        category="课程设计",
        title="评审要看学生现场演示和解释",
        signal="贵州青少年AI决赛设AIGC限时创作、智能体现场制作和硬件答辩。上海“联通杯”职教组要求可试玩游戏及现场问答。",
        detail="现场评审要求作品能在准备时间内运行。游戏团队还需要让陌生玩家快速理解玩法，并解释设计选择和测试结果。",
        application="课程设计可安排一次同学试玩，由学生现场排查一处反馈并解释修正方式。",
    ),
    MarketObservation(
        category="产品开发",
        title="报名、交件和答辩需要各自的提醒",
        signal="广东小程序12月6日报名截止、12月12日排线上场次。IASC 12月15日登记、20日交件。WAICY已通过邮件通知全球直播入围队。",
        detail="一个赛事往往有多个节点。临近报名截止的团队可能只剩几天制作，已交件的队伍还要等候答辩场次。",
        application="课程运营按学生所在赛区和当前阶段推送提醒。来源互相冲突的节点标待主办确认。",
    ),
    MarketObservation(
        category="招生卖点",
        title="区域路径先核对学校与组队资格",
        signal="苏州园区嘉年华和江苏RoboAman均由学校报名。香港教育局AI四格漫画每校至多交10件，香港教育城学生创新大赛允许同校多队参赛。",
        detail="校内参与、校级推荐与对外竞奖各有名额。对有校级入口的赛事，学生需要及早了解学校的收件时间。",
        application="咨询表记录地区、年级、学校和已有资格。给报名学校一份内部征集、校内初选和赛事递交的时间表。",
    ),
    MarketObservation(
        category="课程设计",
        title="过程证据变成作品的一部分",
        signal="香港“阅·创”推荐短片需交全部提示词。IASC要求学生用两分钟无脚本问答解释AI参与了什么，以及团队如何做决定。",
        detail="过程材料说明学生如何筛选生成结果、改写方案并验证作品。保留时间和提交范围按具体比赛要求设置。",
        application="每节项目课记录一次学生做过的选择，并附当时的提示词、修改前后样例或试玩反馈。",
    ),
    MarketObservation(
        category="产品开发",
        title="算法赛和项目赛需要不同训练",
        signal="福建AI创新赛同时有图形化编程、Python编程和物联网挑战。IASC把英文路演与问答列为必交，Technovation要有经用户测试的可运行作品。",
        detail="算法赛要练解题和验证。项目赛的考察分别可能侧重问题洞察、路演问答或实现与用户测试，备赛周期也会不同。",
        application="给学生展示算法题样例、英文项目路演和可运行产品三个起点，按兴趣与已有技能分配训练。",
    ),
    MarketObservation(
        category="招生卖点",
        title="AI安全与伦理正在变成差异化方向",
        signal="Stossel AI Challenge把对话与反思作为交付。Technovation 2027要求中、高年龄组解释至少两项伦理考量。香港AI四格漫画可选‘智能向善’副题。",
        detail="可以从一次回答的出处查证练起，让学生展示哪条证据改变了判断，再迁移到自己作品的隐私或可及性检查。",
        application="加入一份“初答、补证、修订”的课堂记录。提交公开对话或演示链接前，检查是否包含学生个人资料。",
    ),
    MarketObservation(
        category="产品开发",
        title="软件与实物赛道需要不同准备",
        signal="浙江把C++和智能体设计放在线上，ROS和实物编程安排在线下。福建区分图形化编程、三维物联网和实物编程项目。",
        detail="赛事名称相同也可能有不同的设备、场地和测试条件，软件线上交件与硬件现场任务要分别预留准备时间。",
        application="软件项目配置作品测试和线上提交演练，硬件项目安排器材预算、备件、装运与现场排障。",
    ),
    MarketObservation(
        category="课程设计",
        title="先区分用AI制作与让作品运行AI",
        signal="上海‘AI智码创想’交可运行源码。香港教育城允许用AI或IoT回应生活问题。Hack Club允许AI协助写代码，要求学生理解代码，并限制生成素材。",
        detail="AI可以参与材料生成、开发过程或产品运行。每类赛事对核心功能、代码交付和生成内容披露有各自要求。",
        application="课程立项时先写清交付形态、AI发挥作用的步骤和验证方法，学生据此安排制作。",
    ),
    MarketObservation(
        category="产品开发",
        title="成绩查询与获奖公示是不同节点",
        signal="贵州12月2日开放本队成绩和排名查询，获奖公示另发。亚太青年AIGC公示的季军与殿军各比原章程少1件。",
        detail="赛事规则可以概括计划奖项，实发统计需要更新到公示或最终结果。参赛队查成绩和收到证书也各有节点。",
        application="按赛事版本记录入围数、完赛队数和获奖数，给每项数字附上公告日期。向外分享时使用组别统计。",
    ),
    MarketObservation(
        category="产品开发",
        title="报名资格之外还要审查公开权利与真实成本",
        signal="福建AI创新赛报到需出示意外险凭证。香港AI四格漫画的获奖作可公开展示，学校提交前须征得学生和家长同意。",
        detail="比赛前需要从报名页和专项规程分别确认家庭的支出，以及学生作品可能在哪些场合展示、留存或改编。",
        application="报名说明逐项列费用。提交前安排家长和学生共同核对作品链接、出镜与公开使用条款。",
    ),
    MarketObservation(
        category="课程设计",
        title="同一个生活主题可以做成短片或解决方案",
        signal="香港‘阅·创’用两分钟短片解释理财。香港教育城从家庭、校园、社区三类场景征集科技方案，报名即交建议书。",
        detail="科普短片先核对概念和受众，方案短片还需要交代现实问题、观察依据和建议如何验证。",
        application="用家庭预算或校园废物做主题，让学生先说明谁遇到什么问题，再选择拍短片或写一份可测试的方案。",
    ),
    MarketObservation(
        category="课程设计",
        title="同一赛事需要按学段设计不同成果",
        signal="上海“AI智码创想”小学组要求至少三项可交互功能，中学组建议从问题调研出发并展示技术逻辑。CodeFest则按年龄分别交离线游戏或上线网站。",
        detail="分龄既可能改变作品载体，也可能改变同一种作品的考察重点。课程样例可以明确展示低龄表达和高龄验证的区别。",
        application="同一生活场景可先做图解和操作演示，再扩展为可运行小程序、调研记录和用户测试。",
    ),
    MarketObservation(
        category="产品开发",
        title="项目支持要遵守学生原创与协助边界",
        signal="香港AI四格漫画要求生成式AI原创作品。Hack Club允许AI辅助代码、禁止AI生成图像或音频。广东小程序演示要求学生出镜。",
        detail="可以提供通用技能练习、供选择的工具和测试反馈。由学生团队完成其承诺的作品、录制演示并解释项目中的重要取舍。",
        application="辅导按赛规保存学生分工、参考来源和版本变化，提交前检查成人协助范围及旧作使用条件。",
    ),
    MarketObservation(
        category="课程设计",
        title="互动网页让观众亲手验证一个概念",
        signal="Hack Club的Explorables收可在浏览器运行的互动解释网页，观众可通过按钮、滑杆或实例测试自己的猜测。",
        detail="作品的交互应帮助观众理解概念。挑出一个变量和一个可以观察的结果，就能做出第一版。",
        application="让学生从一道概率题或生活科学现象出发，设计‘先预测、再操作、看结果’的环节，并让同学试用。",
    ),
    MarketObservation(
        category="课程设计",
        title="AI漫画先写清四格故事",
        signal="香港教育局AI四格漫画把内容与主题列为50分，创意和视觉各25分。作品需有短标题和设计理念。",
        detail="四格作品要靠人物的行动和转折表达主题。图像生成后的连续性、画面文字与错字也需要学生逐格核对。",
        application="先写四格分镜和一句想说的话，再生成图像。让同学遮住标题读一遍，复述自己从画面读出的意思。",
    ),
]


def format_date_label(date: str) -> str:
    year, month, day = date.split("-")
    return f"{year} / {month} / {day}"


def split_feature_bullet(text: str) -> tuple[str, str]:
    titled_sentence = re.match(r"^`([^`]+)`。\s*(.+)$", text.strip())
    if titled_sentence:
        return titled_sentence[1], titled_sentence[2]
    for separator in ("：", ":"):
        if separator in text:
            title, rest = text.split(separator, 1)
            return title.strip().strip("`"), rest.strip()
    return text.strip().strip("`"), text.strip()


def summarize_for_card(text: str, limit: int) -> str:
    text = sanitize_public_text(text)
    plain = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", text)
    plain = re.sub(r"`([^`]+)`", r"\1", plain)
    plain = re.sub(r"\s+", " ", plain).strip()
    if len(plain) <= limit:
        return plain
    return plain[:limit].rstrip("，、；：,. ") + "…"


def is_internal_text(text: str) -> bool:
    return any(pattern.search(text) for pattern in INTERNAL_TEXT_REGEXES)


def sanitize_public_text(text: str) -> str:
    for old, new in PUBLIC_TEXT_REPLACEMENTS:
        text = text.replace(old, new)
    return text


def public_bullets(items: list[str]) -> list[str]:
    return [sanitize_public_text(item) for item in items if not is_internal_text(item)]


def public_section_content(title: str, content: str) -> str:
    if title in INTERNAL_SECTION_TITLES:
        return ""
    if title == "主表":
        return content

    filtered_lines: list[str] = []
    skipping_continuation = False
    for raw in content.splitlines():
        stripped = raw.strip()
        if not stripped:
            skipping_continuation = False
            filtered_lines.append(raw)
            continue

        is_bullet = bool(re.match(r"^[-*]\s+", stripped))
        if is_bullet:
            skipping_continuation = is_internal_text(stripped)
            if not skipping_continuation:
                filtered_lines.append(sanitize_public_text(raw))
            continue

        if skipping_continuation:
            continue
        if not is_internal_text(stripped):
            filtered_lines.append(sanitize_public_text(raw))

    return "\n".join(filtered_lines).strip()


def extract_trend_card_data(text: str) -> tuple[str, str, str]:
    cleaned = re.sub(r"`([^`]+)`", r"\1", text).strip()
    label, _ = split_feature_bullet(text)
    label = label or cleaned

    title = label
    change_type = "持续跟进"
    for marker in ("已", "仍", "进入", "新增", "出现", "到达", "继续"):
        if marker in label:
            maybe_title, maybe_type = label.split(marker, 1)
            if maybe_title.strip():
                raw_title = maybe_title.strip()
                prefix = ""
                if raw_title.endswith("官网首页"):
                    prefix = "官网首页"
                elif raw_title.endswith("官网"):
                    prefix = "官网"
                elif raw_title.endswith("注册页"):
                    prefix = "注册页"
                elif raw_title.endswith("页面"):
                    prefix = "页面"
                title = re.sub(r"\s*(官网首页|官网|注册页|页面)$", "", raw_title)
                change_type = f"{prefix}{marker}{maybe_type}".strip()
                break

    dates = re.findall(r"\d{4}-\d{2}-\d{2}(?:\s\d{2}:\d{2}(?:\s(?:KST|PT|PDT|PST|EST|EDT|AoE))?)?", cleaned)
    key_dates = " / ".join(dates[:3]) if dates else "本条为状态或规则说明"
    return summarize_for_card(title, 22), summarize_for_card(change_type, 24), key_dates


def normalize_heading(text: str) -> str:
    return re.sub(r"^#+\s*", "", text).strip()


def split_sections(lines: list[str]) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw in lines:
        normalized = normalize_heading(raw.strip())
        if normalized in SECTION_TITLES:
            current = normalized
            sections[current] = []
            continue
        if current is not None:
            sections[current].append(raw.rstrip())
    return {key: "\n".join(value).strip() for key, value in sections.items()}


def extract_bullets(text: str) -> list[str]:
    items: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        match = re.match(r"^[-*]\s*(.+)$", stripped)
        if match:
            items.append(match.group(1).strip())
    return items


def parse_report(path: Path) -> Report:
    text = path.read_text(encoding="utf-8").strip()
    lines = text.splitlines()
    title = normalize_heading(lines[0].strip())
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", title)
    if not date_match:
        raise ValueError(f"Could not find date in title: {title}")
    date = date_match.group(1)
    sections = split_sections(lines[1:])
    summary_bullets = public_bullets(extract_bullets(sections.get("今日变化提醒", "")))
    if not summary_bullets:
        summary_bullets = ["查看本日报主表中的赛事信息、报名节点与成果要求。"]
    return Report(
        date=date,
        title=title,
        summary_bullets=summary_bullets,
        archive_headline=summary_bullets[0],
        archive_summary=summary_bullets[1] if len(summary_bullets) > 1 else summary_bullets[0],
        trend_bullets=summary_bullets[:3],
        detail_path=f"daily/{date}.html",
        sections=sections,
        source_path=str(path),
    )


def collect_reports(root: Path) -> list[Report]:
    reports = [parse_report(path) for path in sorted((root / "reports").glob("youth-ai-competitions-*.md"))]
    return sorted(reports, key=lambda item: item.date, reverse=True)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", text.lower()).strip("-")


def render_inline(text: str) -> str:
    text = sanitize_public_text(text)
    placeholders: list[str] = []

    def store(fragment: str) -> str:
        placeholders.append(fragment)
        return f"__HTML_PLACEHOLDER_{len(placeholders) - 1}__"

    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        lambda match: store(
            f'<a href="{html.escape(match.group(2), quote=True)}">{html.escape(match.group(1))}</a>'
        ),
        text,
    )
    text = re.sub(
        r"`([^`]+)`",
        lambda match: store(f"<code>{html.escape(match.group(1))}</code>"),
        text,
    )
    text = re.sub(
        r"(?<![\(\"=])(https?://[^\s<)]+)",
        lambda match: store(
            f'<a href="{html.escape(match.group(1), quote=True)}">{html.escape(match.group(1))}</a>'
        ),
        text,
    )

    escaped = html.escape(text)
    for index, fragment in enumerate(placeholders):
        escaped = escaped.replace(f"__HTML_PLACEHOLDER_{index}__", fragment)
    return escaped


def render_markdown_table(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    table_lines = [line for line in lines if line.startswith("|") and line.endswith("|")]
    if len(table_lines) < 2:
        return render_rich_text(text)

    headers = [cell.strip() for cell in table_lines[0].strip("|").split("|")]
    rows = []
    for line in table_lines[2:]:
        rows.append([cell.strip() for cell in line.strip("|").split("|")])

    thead = "".join(f"<th>{render_inline(cell)}</th>" for cell in headers)
    tbody_rows = []
    for row in rows:
        cells = "".join(f"<td>{render_inline(cell)}</td>" for cell in row)
        tbody_rows.append(f"<tr>{cells}</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{"".join(tbody_rows)}</tbody></table></div>'


def render_rich_text(text: str) -> str:
    blocks: list[str] = []
    current_list: list[str] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        bullet = re.match(r"^[-*]\s*(.+)$", stripped)
        if bullet:
            current_list.append(f"<li>{render_inline(bullet.group(1).strip())}</li>")
            continue
        if current_list:
            blocks.append(f"<ul>{''.join(current_list)}</ul>")
            current_list = []
        if stripped:
            blocks.append(f"<p>{render_inline(stripped)}</p>")
    if current_list:
        blocks.append(f"<ul>{''.join(current_list)}</ul>")
    return "".join(blocks)


def render_detail_section(title: str, content: str) -> str:
    if title in {"主表", "待核实线索"}:
        body = render_markdown_table(content)
    else:
        body = render_rich_text(content)
    return f'<section id="{slugify(title)}"><h2>{html.escape(title)}</h2>{body}</section>'


def render_archive_item(report: Report) -> str:
    return f"""
    <article class="archive-item">
      <strong>{html.escape(report.date)}</strong>
      <div>
        <div class="headline">{render_inline(report.archive_headline)}</div>
        <p>{render_inline(report.archive_summary)}</p>
      </div>
      <a class="jump" href="{html.escape(report.detail_path)}">阅读全文</a>
    </article>
    """


def render_trend_card(bullet: str, index: int) -> str:
    title, change_type, key_dates = extract_trend_card_data(bullet)
    _, description = split_feature_bullet(bullet)
    return f"""
    <article class="trend-card">
      <div class="tag">趋势 {index}</div>
      <h3>{render_inline(title)}</h3>
      <div class="trend-meta">
        <div class="meta-row"><span class="meta-label">变化</span><span>{render_inline(change_type)}</span></div>
        <div class="meta-row"><span class="meta-label">关键日期</span><span>{html.escape(key_dates)}</span></div>
      </div>
      <p>{render_inline(summarize_for_card(description, 66))}</p>
    </article>
    """


def render_market_sticker(observation: MarketObservation, index: int) -> str:
    return f"""
    <details class="market-sticker">
      <summary>
        <span class="sticker-number">{index:02d}</span>
        <span class="sticker-copy">
          <span class="sticker-category">{html.escape(observation.category)}</span>
          <strong>{render_inline(observation.title)}</strong>
          <span>{render_inline(observation.signal)}</span>
        </span>
      </summary>
      <div class="sticker-detail">
        <p>{render_inline(observation.detail)}</p>
        <div class="sticker-application">{render_inline(observation.application)}</div>
      </div>
    </details>
    """


def market_observations_json() -> list[dict[str, str]]:
    return [
        {
            "category": observation.category,
            "title": observation.title,
            "signal": observation.signal,
            "detail": observation.detail,
            "application": observation.application,
        }
        for observation in MARKET_OBSERVATIONS
    ]


def write_assets(assets_dir: Path) -> None:
    css = """/* 暖灰苹果风赛事日报站样式 */
:root {
  --bg: linear-gradient(180deg, #ebe6de 0%, #f3f0eb 38%, #e0d8ce 100%);
  --paper: rgba(255, 255, 255, 0.68);
  --paper-strong: rgba(255, 255, 255, 0.84);
  --ink: #1f1f20;
  --muted: #686259;
  --line: rgba(33, 28, 22, 0.08);
  --accent: #a95a2a;
  --link: #0a66d1;
  --marker-bg: #f2dfbf;
  --marker-bg-soft: rgba(169, 90, 42, 0.1);
  --marker-border: rgba(139, 82, 35, 0.28);
  --marker-ink: #58361f;
  --shadow: 0 20px 60px rgba(76, 56, 35, 0.08);
  --radius-xl: 34px;
  --radius-lg: 26px;
  --radius-md: 18px;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Helvetica Neue", sans-serif;
  color: var(--ink);
  background:
    radial-gradient(circle at 10% 0%, rgba(244, 209, 170, 0.42), transparent 22%),
    radial-gradient(circle at 90% 5%, rgba(255, 255, 255, 0.75), transparent 18%),
    radial-gradient(circle at 65% 100%, rgba(196, 183, 170, 0.24), transparent 28%),
    var(--bg);
}
a { color: var(--link); text-decoration: none; }
a:hover { text-decoration: underline; }
.page { width: min(1120px, calc(100vw - 32px)); margin: 0 auto; padding: 40px 0 72px; }
.hero, .detail-hero { padding: 28px 0 24px; }
.hero { text-align: center; }
.eyebrow { color: var(--accent); font-size: 13px; font-weight: 700; margin-bottom: 10px; }
.hero h1, .detail-hero h1 { font-size: clamp(42px, 6vw, 64px); line-height: 1.02; letter-spacing: -0.045em; margin: 0; }
.hero p { color: var(--muted); font-size: clamp(18px, 2.3vw, 22px); line-height: 1.45; max-width: 760px; margin: 18px auto 0; }
.feature, .trend-card, .summary-card, .detail-card, .archive-wrap, .toc {
  background: var(--paper);
  border: 1px solid rgba(255,255,255,0.45);
  box-shadow: var(--shadow);
  backdrop-filter: blur(14px);
}
.feature { border-radius: var(--radius-xl); padding: 28px; display: grid; grid-template-columns: 1.3fr .85fr; gap: 20px; }
.feature-copy .feature-tag { color: var(--muted); font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; margin-top: 2px; }
.feature-copy h2 { font-size: clamp(24px, 3vw, 40px); line-height: 1.18; letter-spacing: -0.03em; margin: 8px 0 10px; max-width: 12ch; }
.feature-copy .feature-lead { color: var(--muted); font-size: 16px; line-height: 1.65; max-width: 46ch; margin: 0 0 18px; }
.bullet-list { margin: 20px 0 0; padding-left: 22px; line-height: 1.8; }
.bullet-list li { margin-bottom: 8px; }
.summary-card { border-radius: var(--radius-lg); padding: 22px; display: flex; flex-direction: column; justify-content: space-between; gap: 18px; background: linear-gradient(180deg, rgba(255,255,255,0.9), rgba(250,247,242,0.82)); }
.summary-card .card-label { color: var(--accent); font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; }
.summary-card .date-chip { display: inline-flex; align-items: center; width: fit-content; border-radius: 999px; background: rgba(169, 90, 42, 0.1); color: #7a4d2f; border: 1px solid rgba(169, 90, 42, 0.16); padding: 10px 14px; font-size: 13px; font-weight: 700; letter-spacing: 0.08em; }
.summary-card .claim { font-size: clamp(18px, 1.8vw, 24px); line-height: 1.45; letter-spacing: -0.02em; margin-top: 0; display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; }
.summary-card .cta { margin-top: 6px; color: var(--accent); font-weight: 700; }
.section { margin-top: 42px; }
.section-head { text-align: center; margin-bottom: 18px; }
.section-head h2 { font-size: 38px; line-height: 1.08; letter-spacing: -0.035em; margin: 0; }
.section-head p { color: var(--muted); font-size: 17px; margin: 8px 0 0; }
.trend-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.trend-card { border-radius: 28px; padding: 22px; }
.trend-card .tag { color: var(--accent); font-size: 12px; font-weight: 700; margin-bottom: 10px; }
.trend-card h3 { font-size: clamp(20px, 1.9vw, 28px); line-height: 1.2; letter-spacing: -0.025em; margin: 0 0 14px; }
.trend-meta { display: grid; gap: 8px; margin-bottom: 14px; }
.meta-row { display: grid; grid-template-columns: 64px 1fr; gap: 10px; align-items: start; padding: 8px 0; border-top: 1px solid var(--line); }
.meta-row:first-child { border-top: 0; padding-top: 0; }
.meta-label { color: var(--muted); font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; }
.meta-row span:last-child { font-size: 15px; line-height: 1.5; }
.trend-card p { color: var(--muted); font-size: 14px; line-height: 1.65; margin: 0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.market-board { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.market-sticker {
  border: 1px solid rgba(139, 82, 35, 0.16);
  border-radius: 24px;
  background:
    linear-gradient(135deg, rgba(255,255,255,0.9), rgba(246, 226, 193, 0.72)),
    var(--paper);
  box-shadow: 0 14px 34px rgba(76, 56, 35, 0.08);
  overflow: hidden;
}
.market-sticker summary {
  display: grid;
  grid-template-columns: 46px 1fr;
  gap: 14px;
  padding: 18px 20px;
  cursor: pointer;
  list-style: none;
}
.market-sticker summary::-webkit-details-marker { display: none; }
.market-sticker summary::after {
  content: "展开";
  grid-column: 2;
  width: fit-content;
  margin-top: 2px;
  border-radius: 999px;
  border: 1px solid rgba(169, 90, 42, 0.18);
  color: #7a4d2f;
  background: rgba(255,255,255,0.56);
  padding: 6px 10px;
  font-size: 12px;
  font-weight: 700;
}
.market-sticker[open] summary::after { content: "收起"; }
.sticker-number {
  display: inline-grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 14px;
  background: rgba(169, 90, 42, 0.14);
  color: #7a4d2f;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}
.sticker-copy { display: grid; gap: 7px; }
.sticker-category { color: var(--accent); font-size: 12px; font-weight: 800; }
.sticker-copy strong { font-size: 19px; line-height: 1.25; letter-spacing: -0.02em; }
.sticker-copy span:last-child { color: var(--muted); font-size: 14px; line-height: 1.65; }
.sticker-detail { padding: 0 20px 20px 80px; }
.sticker-detail p { color: var(--muted); line-height: 1.75; margin: 0 0 12px; }
.sticker-application {
  border-left: 3px solid rgba(169, 90, 42, 0.4);
  background: rgba(255,255,255,0.44);
  border-radius: 0 16px 16px 0;
  padding: 12px 14px;
  line-height: 1.7;
}
.archive-wrap { border-radius: var(--radius-xl); overflow: hidden; }
.archive-item { display: grid; grid-template-columns: 120px 1fr 110px; gap: 18px; padding: 20px 24px; border-top: 1px solid var(--line); align-items: center; }
.archive-item:first-child { border-top: 0; }
.archive-item .headline { font-size: 18px; margin-bottom: 8px; line-height: 1.55; }
.archive-item p { margin: 0; color: var(--muted); line-height: 1.6; font-size: 14px; }
.archive-item .jump { justify-self: end; color: var(--accent); font-weight: 700; }
.archive-item .headline code {
  background: rgba(169, 90, 42, 0.14);
  border: 1px solid rgba(169, 90, 42, 0.16);
  color: #7f4d2d;
  box-shadow: inset 0 -1px 0 rgba(169, 90, 42, 0.08);
}
.archive-item p code {
  background: rgba(169, 90, 42, 0.08);
  border: 1px solid rgba(169, 90, 42, 0.1);
  color: #87624a;
}
.detail-layout { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 24px; align-items: start; }
.toc { border-radius: 24px; padding: 18px; position: sticky; top: 18px; }
.toc h3 { margin: 0 0 12px; font-size: 18px; }
.toc ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.toc a { color: var(--muted); font-size: 14px; }
.detail-card { border-radius: var(--radius-xl); padding: 28px; min-width: 0; }
.detail-card section + section { margin-top: 28px; }
.detail-card h2 { font-size: 28px; line-height: 1.15; letter-spacing: -0.025em; margin: 0 0 14px; }
.detail-card p { line-height: 1.8; margin: 10px 0; }
.detail-card ul { padding-left: 22px; line-height: 1.8; }
.detail-card li { padding-left: 4px; }
.detail-card li::marker { color: var(--accent); }
.table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 20px; background: var(--paper-strong); }
table { width: 100%; border-collapse: collapse; min-width: 860px; }
th, td { text-align: left; vertical-align: top; padding: 14px 16px; border-top: 1px solid var(--line); line-height: 1.65; }
thead th { border-top: 0; font-size: 14px; color: var(--muted); font-weight: 700; background: rgba(255,255,255,.52); }
.footer-nav { margin-top: 28px; display: flex; justify-content: space-between; gap: 12px; }
code {
  background: linear-gradient(180deg, rgba(246, 226, 193, 0.96), rgba(235, 204, 158, 0.86));
  border-radius: 7px;
  padding: .06em .38em .08em;
  border: 1px solid var(--marker-border);
  color: var(--marker-ink);
  box-shadow: inset 0 -1px 0 rgba(112, 65, 29, 0.13), 0 1px 0 rgba(255,255,255,.55);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: .92em;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}
td code,
th code,
.archive-item p code,
.trend-card code {
  background: var(--marker-bg-soft);
  border-color: rgba(139, 82, 35, 0.16);
  color: #6d4229;
  box-shadow: none;
}
@media (max-width: 900px) {
  .feature, .detail-layout, .trend-grid, .market-board, .archive-item { grid-template-columns: minmax(0, 1fr); }
  .archive-item .jump { justify-self: start; }
  .toc { position: static; }
  .sticker-detail { padding-left: 20px; }
  .page { width: min(100vw - 20px, 1120px); padding-top: 24px; }
}
"""
    js = """document.documentElement.dataset.site = 'youth-ai-competitions-daily';"""
    (assets_dir / "site.css").write_text(css, encoding="utf-8")
    (assets_dir / "site.js").write_text(js, encoding="utf-8")


def write_json_index(path: Path, reports: list[Report]) -> None:
    path.write_text(
        json.dumps(
            [
                {
                    "date": report.date,
                    "title": report.title,
                    "archiveHeadline": report.archive_headline,
                    "archiveSummary": report.archive_summary,
                    "summaryBullets": report.summary_bullets[:3],
                    "detailPath": report.detail_path,
                    "marketObservations": market_observations_json() if index == 0 else [],
                }
                for index, report in enumerate(reports)
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def write_homepage(path: Path, reports: list[Report]) -> None:
    latest = reports[0]
    latest_date_label = format_date_label(latest.date)
    feature_title, feature_lead = split_feature_bullet(latest.archive_headline)
    feature_lead = summarize_for_card(feature_lead, 86)
    archive_items = "\n".join(render_archive_item(report).rstrip() for report in reports)
    trend_cards = "\n".join(
        render_trend_card(bullet, idx).rstrip()
        for idx, bullet in enumerate(latest.summary_bullets[:5], start=1)
    )
    market_stickers = "\n".join(
        render_market_sticker(observation, idx).rstrip()
        for idx, observation in enumerate(MARKET_OBSERVATIONS, start=1)
    )
    latest_bullets = "".join(
        f"<li>{render_inline(summarize_for_card(item, 56))}</li>" for item in latest.summary_bullets[:3]
    )
    summary_claim = summarize_for_card(latest.archive_summary, 60)
    path.write_text(
        f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(latest.title)}</title>
  <link rel="stylesheet" href="assets/site.css">
</head>
<body>
  <main class="page">
    <section class="hero">
      <div class="eyebrow">Youth AI Competitions Daily</div>
      <h1>青少年AI赛事资料更新</h1>
      <p>聚焦新增赛事、报名截止、赛程变化与奖项调整的持续日报站点。</p>
    </section>
    <section class="feature">
      <div class="feature-copy">
        <div class="eyebrow">最新日报</div>
        <div class="feature-tag">核心变化</div>
        <h2>{render_inline(feature_title)}</h2>
        <p class="feature-lead">{render_inline(feature_lead)}</p>
        <ul class="bullet-list">{latest_bullets}</ul>
      </div>
      <article class="summary-card">
        <div>
          <div class="card-label">今日更新</div>
          <div class="date-chip">{html.escape(latest_date_label)}</div>
        </div>
        <div class="claim">{render_inline(summary_claim)}</div>
        <a class="cta" href="{html.escape(latest.detail_path)}">查看当日详情页 →</a>
      </article>
    </section>
    <section class="section">
      <div class="section-head">
        <h2>市场观察</h2>
        <p>从截至目前的日报中提炼课程、产品和招生可复用判断。</p>
      </div>
      <div class="market-board">{market_stickers}</div>
    </section>
    <section class="section">
      <div class="section-head">
        <h2>最新日报判断</h2>
        <p>最近几天最值得优先关注的赛事变化。</p>
      </div>
      <div class="trend-grid">{trend_cards}</div>
    </section>
    <section class="section">
      <div class="section-head">
        <h2>历史归档</h2>
        <p>按日期查看每一篇青少年AI赛事日报。</p>
      </div>
      <div class="archive-wrap">{archive_items}</div>
    </section>
  </main>
</body>
</html>""",
        encoding="utf-8",
    )


def write_detail_pages(root: Path, reports: list[Report]) -> None:
    daily_dir = root / "daily"
    for index, report in enumerate(reports):
        prev_link = reports[index - 1].detail_path if index > 0 else ""
        next_link = reports[index + 1].detail_path if index + 1 < len(reports) else ""
        public_sections = [
            (name, content)
            for name in PUBLIC_SECTION_TITLES
            if (content := public_section_content(name, report.sections.get(name, "")))
        ]
        nav_links = "".join(
            f'<li><a href="#{slugify(name)}">{html.escape(name)}</a></li>' for name, _ in public_sections
        )
        body = "".join(render_detail_section(name, content) for name, content in public_sections)
        prev_html = f'<a href="../{prev_link}">← 更新的日报</a>' if prev_link else ""
        next_html = f'<a href="../{next_link}">更早的日报 →</a>' if next_link else ""
        html_text = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(report.title)}</title>
  <link rel="stylesheet" href="../assets/site.css">
</head>
<body>
  <main class="page">
    <section class="detail-hero">
      <div class="eyebrow"><a href="../index.html">返回首页</a></div>
      <h1>{html.escape(report.title)}</h1>
    </section>
    <div class="detail-layout">
      <aside class="toc">
        <h3>目录</h3>
        <ul>{nav_links}</ul>
      </aside>
      <article class="detail-card">
        {body}
        <div class="footer-nav">
          <span>{prev_html}</span>
          <span>{next_html}</span>
        </div>
      </article>
    </div>
  </main>
</body>
</html>"""
        (daily_dir / f"{report.date}.html").write_text(html_text, encoding="utf-8")


def build_site(root: Path) -> None:
    reports = collect_reports(root)
    if not reports:
        raise ValueError("No reports found in reports/")
    assets_dir = root / "assets"
    daily_dir = root / "daily"
    data_dir = root / "site-data"
    assets_dir.mkdir(parents=True, exist_ok=True)
    daily_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    write_assets(assets_dir)
    write_json_index(data_dir / "reports.json", reports)
    write_homepage(root / "index.html", reports)
    write_detail_pages(root, reports)


if __name__ == "__main__":
    build_site(Path.cwd())
