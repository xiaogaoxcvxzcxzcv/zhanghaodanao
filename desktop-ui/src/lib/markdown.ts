/**
 * 共享工具库
 * 
 * Markdown渲染、公众号排版、SSE流读取、字数统计、日期格式化
 */

// ===== Markdown → HTML =====

export function renderMarkdownToHTML(md: string): string {
  if (!md) return '';
  let html = md;

  // 代码块
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code class="language-$1">$2</code></pre>');
  // 行内代码
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  // 图片
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" style="max-width:100%;" />');
  // 链接
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" style="color:#576b95;">$1</a>');
  // 标题
  html = html.replace(/^### (.+)$/gm, '<h3 style="font-size:16px;font-weight:bold;margin:20px 0 10px;">$1</h3>');
  html = html.replace(/^## (.+)$/gm, '<h2 style="font-size:18px;font-weight:bold;margin:24px 0 12px;">$1</h2>');
  html = html.replace(/^# (.+)$/gm, '<h1 style="font-size:22px;font-weight:bold;margin:28px 0 14px;">$1</h1>');
  // 粗体/斜体
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  // 引用
  html = html.replace(/^> (.+)$/gm, '<blockquote style="border-left:3px solid #ddd;padding-left:12px;color:#666;margin:12px 0;">$1</blockquote>');
  // 无序列表
  html = html.replace(/^[*-] (.+)$/gm, '<li style="margin-left:20px;">$1</li>');
  // 有序列表
  html = html.replace(/^\d+\. (.+)$/gm, '<li style="margin-left:20px;">$1</li>');
  // 段落
  html = html.replace(/\n\n/g, '</p><p style="margin:12px 0;line-height:1.8;">');
  html = '<p style="margin:12px 0;line-height:1.8;">' + html + '</p>';

  return html;
}

// ===== 公众号排版主题 =====

export interface WechatTheme {
  id: string;
  name: string;
  emoji: string;
  primary: string;
  primaryLight: string;
  bg: string;
  textColor: string;
  titleColor: string;
  subtitleColor: string;
}

export interface TitleStyle {
  id: string;
  name: string;
  renderH1: (content: string, theme: WechatTheme, fontSize: number) => string;
  renderH2: (content: string, theme: WechatTheme, fontSize: number) => string;
  renderH3: (content: string, theme: WechatTheme, fontSize: number) => string;
}

export interface DividerStyle {
  id: string;
  name: string;
  render: (theme: WechatTheme) => string;
}

/** 排版规则参数 */
export interface LayoutRules {
  /** 正文字号 px */
  fontSize: number;
  /** 行间距倍数 */
  lineHeight: number;
  /** 字间距 px */
  letterSpacing: number;
  /** 段间距 px */
  paragraphSpacing: number;
  /** 对齐方式: left / justify */
  textAlign: 'left' | 'justify';
  /** 首行缩进 em（0=不缩进，2=缩进2字符） */
  textIndent?: number;
}

// ===== 赛道模板 =====

/** 赛道模板：决定排版参数组合 + 分段策略 */
export interface TrackPreset {
  id: string;
  name: string;
  emoji: string;
  description: string;
  /** 推荐主题 */
  themeId: string;
  /** 推荐标题样式 */
  titleStyleId: string;
  /** 推荐分隔线样式 */
  dividerStyleId: string;
  /** 推荐排版规则 */
  layoutRulesId: string;
  /** 推荐首句高亮 */
  highlightChars: number;
  /** 推荐段间距覆盖（0=跟随排版规则） */
  paragraphSpacing: number;
  /** 短句独立阈值：≤该字数且有句号的句子独立成段（0=关闭，使用4行合并规则） */
  shortSentenceThreshold: number;
  /** 是否首行缩进 */
  textIndent: number;
  /** 是否粗体文字（中老年友好） */
  boldText?: boolean;
}

/** 6套赛道预设 */
export const TRACK_PRESETS: TrackPreset[] = [
  {
    id: 'general',
    name: '通用',
    emoji: '🌐',
    description: '中庸平衡，极短句独立',
    themeId: 'warm',
    titleStyleId: 'underline',
    dividerStyleId: 'icon',
    layoutRulesId: 'comfortable',
    highlightChars: 8,
    paragraphSpacing: 0,
    shortSentenceThreshold: 0,
    textIndent: 0,
  },
  {
    id: 'emotion',
    name: '情感故事',
    emoji: '🔥',
    description: '大留白+首行缩进+极短句独立',
    themeId: 'pink',
    titleStyleId: 'underline',
    dividerStyleId: 'icon',
    layoutRulesId: 'spacious',
    highlightChars: 8,
    paragraphSpacing: 25,
    shortSentenceThreshold: 8,
    textIndent: 2,
  },
  {
    id: 'knowledge',
    name: '干货知识',
    emoji: '📚',
    description: '紧凑+小标题清晰+列表友好',
    themeId: 'default',
    titleStyleId: 'gradient',
    dividerStyleId: 'line',
    layoutRulesId: 'comfortable',
    highlightChars: 8,
    paragraphSpacing: 0,
    shortSentenceThreshold: 0,
    textIndent: 0,
  },
  {
    id: 'essay',
    name: '随笔散文',
    emoji: '✍️',
    description: '宽松+首行缩进+极短句独立',
    themeId: 'warm',
    titleStyleId: 'minimal',
    dividerStyleId: 'coze',
    layoutRulesId: 'spacious',
    highlightChars: 0,
    paragraphSpacing: 0,
    shortSentenceThreshold: 8,
    textIndent: 2,
  },
  {
    id: 'business',
    name: '商业财经',
    emoji: '💰',
    description: '专业+两端对齐+数据加粗',
    themeId: 'business',
    titleStyleId: 'dot',
    dividerStyleId: 'dashed',
    layoutRulesId: 'justify',
    highlightChars: 8,
    paragraphSpacing: 0,
    shortSentenceThreshold: 0,
    textIndent: 0,
  },
  {
    id: 'marketing',
    name: '营销卖货',
    emoji: '🎯',
    description: '紧凑+大字+重点高亮',
    themeId: 'coral',
    titleStyleId: 'gradient',
    dividerStyleId: 'none',
    layoutRulesId: 'compact',
    highlightChars: 8,
    paragraphSpacing: 10,
    shortSentenceThreshold: 8,
    textIndent: 0,
    boldText: true,
  },
];

/** 排版规则预设 */
export const LAYOUT_RULES: { id: string; name: string; rules: LayoutRules }[] = [
  {
    id: 'comfortable',
    name: '舒适',
    rules: { fontSize: 15, lineHeight: 1.75, letterSpacing: 0.5, paragraphSpacing: 15, textAlign: 'left' },
  },
  {
    id: 'compact',
    name: '紧凑',
    rules: { fontSize: 14, lineHeight: 1.6, letterSpacing: 0, paragraphSpacing: 10, textAlign: 'left' },
  },
  {
    id: 'spacious',
    name: '宽松',
    rules: { fontSize: 16, lineHeight: 2.0, letterSpacing: 1, paragraphSpacing: 20, textAlign: 'left' },
  },
  {
    id: 'justify',
    name: '两端对齐',
    rules: { fontSize: 15, lineHeight: 1.75, letterSpacing: 0.5, paragraphSpacing: 15, textAlign: 'justify' },
  },
];

// ===== 字号预设 =====

export const FONT_SIZE_PRESETS = [
  { id: '14', name: '14px', value: 14 },
  { id: '15', name: '15px', value: 15 },
  { id: '16', name: '16px', value: 16 },
  { id: '17', name: '17px', value: 17 },
  { id: '18', name: '18px', value: 18 },
] as const;

// ===== 首句高亮预设 =====

export const HIGHLIGHT_PRESETS = [
  { id: '0', name: '关闭', value: 0 },
  { id: '1', name: '开启', value: 1 },
] as const;

// ===== 主题色板 =====

export const wechatThemes: WechatTheme[] = [
  {
    id: 'default', name: '默认蓝', emoji: '🔵',
    primary: '#576b95', primaryLight: '#eef2f8',
    bg: '#ffffff', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#576b95',
  },
  {
    id: 'warm', name: '暖橙', emoji: '🟠',
    primary: '#e8723a', primaryLight: '#fef0e7',
    bg: '#fffcf9', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#d4622e',
  },
  {
    id: 'green', name: '清新绿', emoji: '🟢',
    primary: '#3a9d5c', primaryLight: '#edf7f0',
    bg: '#fcfefc', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#2e7d48',
  },
  {
    id: 'pink', name: '樱花粉', emoji: '🩷',
    primary: '#d4618c', primaryLight: '#fde8ef',
    bg: '#fffbfd', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#c0507a',
  },
  {
    id: 'purple', name: '优雅紫', emoji: '🟣',
    primary: '#7c5cbf', primaryLight: '#f3eff9',
    bg: '#fdfbff', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#6a4aaa',
  },
  {
    id: 'dark', name: '暗夜黑', emoji: '⬛',
    primary: '#60a5fa', primaryLight: '#1e3a5f',
    bg: '#0f172a', textColor: '#c9d1d9', titleColor: '#e6edf3', subtitleColor: '#60a5fa',
  },
  {
    id: 'red', name: '中国红', emoji: '🔴',
    primary: '#c0392b', primaryLight: '#fdecea',
    bg: '#fffafa', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#a83025',
  },
  {
    id: 'business', name: '商务灰', emoji: '⚫',
    primary: '#4a5568', primaryLight: '#edf0f4',
    bg: '#ffffff', textColor: '#1a1a1a', titleColor: '#1a202c', subtitleColor: '#4a5568',
  },
  {
    id: 'coral', name: '珊瑚红', emoji: '🔺',
    primary: '#e8475c', primaryLight: '#fef0f2',
    bg: '#fffafa', textColor: '#1a1a1a', titleColor: '#1a1a1a', subtitleColor: '#d43b4f',
  },
];

// ===== 标题样式 =====

export const TITLE_STYLES: TitleStyle[] = [
  {
    id: 'none',
    name: '关闭',
    renderH1: () => '',
    renderH2: () => '',
    renderH3: () => '',
  },
  {
    id: 'underline',
    name: '底线',
    renderH1: (c, t, fs) =>
      `<section style="text-align:center;margin:30px 0 24px;">` +
      `<p style="font-size:${fs + 7}px !important;font-weight:bold;color:${t.titleColor};margin:0;line-height:1.4;letter-spacing:1px;">${c}</p>` +
      `<section style="width:40px;height:3px;background:${t.primary};margin:12px auto 0;border-radius:2px;"></section>` +
      `</section>`,
    renderH2: (c, t, fs) =>
      `<section style="margin:28px 0 16px;padding-bottom:8px;border-bottom:1px solid ${t.primary};">` +
      `<p style="font-size:${fs + 2}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
    renderH3: (c, t, fs) =>
      `<section style="margin:24px 0 12px;">` +
      `<p style="font-size:${fs}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
  },
  {
    id: 'dot',
    name: '圆点',
    renderH1: (c, t, fs) =>
      `<section style="text-align:center;margin:30px 0 24px;">` +
      `<p style="font-size:${fs + 7}px !important;font-weight:bold;color:${t.titleColor};margin:0;line-height:1.4;letter-spacing:1px;">${c}</p>` +
      `<section style="margin-top:8px;"><p style="font-size:12px;color:${t.primary};margin:0;letter-spacing:4px;">● ● ●</p></section>` +
      `</section>`,
    renderH2: (c, t, fs) =>
      `<section style="margin:28px 0 16px;padding:8px 14px;background:${t.primaryLight};border-radius:6px;">` +
      `<p style="font-size:${fs + 2}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
    renderH3: (c, t, fs) =>
      `<section style="margin:24px 0 12px;padding-left:12px;border-left:4px solid ${t.primary};">` +
      `<p style="font-size:${fs}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
  },
  {
    id: 'gradient',
    name: '渐变',
    renderH1: (c, t, fs) =>
      `<section style="text-align:center;margin:30px 0 24px;">` +
      `<p style="font-size:${fs + 7}px !important;font-weight:bold;color:${t.titleColor};margin:0;line-height:1.4;letter-spacing:1px;">${c}</p>` +
      `<section style="width:60px;height:3px;background:linear-gradient(90deg,${t.primary},${t.primary}44);margin:12px auto 0;border-radius:2px;"></section>` +
      `</section>`,
    renderH2: (c, t, fs) =>
      `<section style="margin:28px 0 16px;padding:10px 16px;background:linear-gradient(135deg,${t.primary},${t.primary}bb);border-radius:6px;">` +
      `<p style="font-size:${fs + 2}px !important;font-weight:bold;color:#ffffff;margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
    renderH3: (c, t, fs) =>
      `<section style="margin:24px 0 12px;padding-left:12px;border-left:4px solid ${t.primary};">` +
      `<p style="font-size:${fs}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
  },
  {
    id: 'minimal',
    name: '极简',
    renderH1: (c, t, fs) =>
      `<section style="text-align:center;margin:30px 0 24px;">` +
      `<p style="font-size:${fs + 7}px !important;font-weight:bold;color:${t.titleColor};margin:0;line-height:1.4;letter-spacing:1px;">${c}</p>` +
      `</section>`,
    renderH2: (c, t, fs) =>
      `<section style="margin:28px 0 16px;padding-left:12px;border-left:4px solid ${t.primary};">` +
      `<p style="font-size:${fs + 2}px !important;font-weight:bold;color:${t.titleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
    renderH3: (c, t, fs) =>
      `<section style="margin:24px 0 12px;">` +
      `<p style="font-size:${fs}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;">${c}</p>` +
      `</section>`,
  },
  {
    id: 'coze',
    name: 'Coze风',
    renderH1: (c, t, fs) =>
      `<section style="text-align:center;margin:30px 0 24px;">` +
      `<p style="font-size:${fs + 7}px !important;font-weight:bold;color:${t.primary};margin:0;line-height:1.4;letter-spacing:1px;">${c}</p>` +
      `<section style="width:32px;height:4px;background:${t.primary};margin:10px auto 0;border-radius:2px;"></section>` +
      `</section>`,
    renderH2: (c, t, fs) =>
      `<section style="margin:28px 0 16px;">` +
      `<p style="font-size:${fs + 2}px !important;font-weight:bold;color:${t.primary};margin:0;line-height:1.5;">${c}</p>` +
      `<section style="width:24px;height:3px;background:${t.primary};margin:6px 0 0;border-radius:2px;opacity:0.4;"></section>` +
      `</section>`,
    renderH3: (c, t, fs) =>
      `<section style="margin:24px 0 12px;">` +
      `<section style="display:inline-block;width:6px;height:6px;background:${t.primary};border-radius:50%;margin-right:8px;vertical-align:middle;"></section>` +
      `<p style="display:inline;font-size:${fs}px !important;font-weight:bold;color:${t.subtitleColor};margin:0;line-height:1.5;vertical-align:middle;">${c}</p>` +
      `</section>`,
  },
];

// ===== 分隔线样式 =====

export const DIVIDER_STYLES: DividerStyle[] = [
  {
    id: 'none',
    name: '关闭',
    render: () => '',
  },
  {
    id: 'line',
    name: '直线',
    render: (t) =>
      `<section style="margin:28px 0;text-align:center;">` +
      `<section style="width:100%;height:1px;background:${t.primary}22;"></section>` +
      `</section>`,
  },
  {
    id: 'dashed',
    name: '虚线',
    render: (t) =>
      `<section style="margin:28px 0;text-align:center;">` +
      `<section style="width:100%;height:0;border-top:1px dashed ${t.primary}44;"></section>` +
      `</section>`,
  },
  {
    id: 'dot',
    name: '点线',
    render: (t) =>
      `<section style="margin:28px 0;text-align:center;">` +
      `<section style="width:100%;height:0;border-top:2px dotted ${t.primary}44;"></section>` +
      `</section>`,
  },
  {
    id: 'icon',
    name: '图标',
    render: (t) =>
      `<section style="margin:28px 0;text-align:center;">` +
      `<p style="font-size:10px;color:${t.primary}66;margin:0;letter-spacing:6px;">✦  ✦  ✦</p>` +
      `</section>`,
  },
  {
    id: 'coze',
    name: 'Coze风',
    render: (t) =>
      `<section style="margin:28px 0;text-align:center;display:flex;align-items:center;justify-content:center;gap:8px;">` +
      `<section style="flex:1;height:1px;background:linear-gradient(90deg,transparent,${t.primary}33);"></section>` +
      `<section style="width:6px;height:6px;background:${t.primary};border-radius:50%;"></section>` +
      `<section style="flex:1;height:1px;background:linear-gradient(90deg,${t.primary}33,transparent);"></section>` +
      `</section>`,
  },
];

// ===== 内容解析器 =====

type NodeType = 'title' | 'h2' | 'h3' | 'paragraph' | 'quote' | 'divider' | 'listItem' | 'codeBlock' | 'image';

interface ContentNode {
  type: NodeType;
  content: string;
  language?: string;
  alt?: string;
  src?: string;
  ordered?: boolean;
}

/** 行内格式化 */
function inlineFormat(text: string, primary: string): string {
  let r = text;
  // 粗体语法
  r = r.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  r = r.replace(/(?<!\*)\*([^*]+)\*(?!\*)/g, '<em>$1</em>');
  r = r.replace(/`([^`]+)`/g, `<span style="background:#f0f0f0;padding:2px 4px;border-radius:3px;font-size:13px;">$1</span>`);
  r = r.replace(/\[([^\]]+)\]\(([^)]+)\)/g, `<span style="color:${primary};">$1</span>`);
  return r;
}

/**
 * 段落首句高亮：将段落第一个标点符号之前的文字用主题色包裹
 * 例如"后来我才慢慢懂得，最动人的..." → "后来我才慢慢懂得"被高亮
 * 需要跳过 HTML 标签，只处理可见文字
 */
function highlightFirstSentence(html: string, _count: number, color: string): string {
  // 逗号、句号等断句标点
  const BREAK_PUNCT = /[，。、！？：；,\.!\?:;…—～\n]/;

  let i = 0;
  let inTag = false;
  let startPos = -1;
  let endPos = -1;

  while (i < html.length) {
    if (html[i] === '<') {
      inTag = true;
      i++;
      continue;
    }
    if (html[i] === '>' && inTag) {
      inTag = false;
      i++;
      continue;
    }
    if (inTag) {
      i++;
      continue;
    }

    if (startPos === -1) startPos = i;

    if (BREAK_PUNCT.test(html[i])) {
      endPos = i;
      break;
    }
    i++;
  }

  if (startPos === -1) return html;
  if (endPos === -1) endPos = i;
  if (endPos <= startPos) return html;

  return (
    html.slice(0, startPos) +
    `<span style="color:${color};font-weight:bold;">` +
    html.slice(startPos, endPos) +
    '</span>' +
    html.slice(endPos)
  );
}

/**
 * 将文本按句号/感叹号/问号拆分成句子
 */
function splitIntoSentences(text: string): string[] {
  const SENTENCE_END = /([。！？]+)/g;
  const parts = text.split(SENTENCE_END);
  const sentences: string[] = [];
  let current = '';
  for (const part of parts) {
    if (SENTENCE_END.test(part)) {
      current += part;
      sentences.push(current);
      current = '';
    } else {
      current += part;
    }
  }
  if (current.trim()) sentences.push(current);
  return sentences;
}

/**
 * 逐行内容解析器
 * 支持 Markdown 和纯文本
 */
function parseContent(text: string): ContentNode[] {
  if (!text.trim()) return [];

  const nodes: ContentNode[] = [];
  const lines = text.split('\n');
  let i = 0;
  let isFirstContent = true;

  while (i < lines.length) {
    const trimmed = lines[i].trim();

    // 空行跳过
    if (trimmed === '') {
      i++;
      continue;
    }

    // 分隔线
    if (/^[-*_]{3,}$/.test(trimmed)) {
      nodes.push({ type: 'divider', content: '' });
      i++;
      continue;
    }

    // 代码块
    if (trimmed.startsWith('```')) {
      const lang = trimmed.slice(3).trim();
      const codeLines: string[] = [];
      let j = i + 1;
      while (j < lines.length && !lines[j].trim().startsWith('```')) {
        codeLines.push(lines[j]);
        j++;
      }
      nodes.push({ type: 'codeBlock', content: codeLines.join('\n'), language: lang });
      i = j + 1;
      isFirstContent = false;
      continue;
    }

    // Markdown 标题
    const headingMatch = trimmed.match(/^(#{1,3})\s+(.+)$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const content = headingMatch[2];
      nodes.push({ type: level === 1 ? 'title' : level === 2 ? 'h2' : 'h3', content });
      i++;
      isFirstContent = false;
      continue;
    }

    // 引用
    if (trimmed.startsWith('>')) {
      const quoteLines: string[] = [trimmed.replace(/^>\s?/, '')];
      let j = i + 1;
      while (j < lines.length && lines[j].trim().startsWith('>')) {
        quoteLines.push(lines[j].trim().replace(/^>\s?/, ''));
        j++;
      }
      nodes.push({ type: 'quote', content: quoteLines.join('<br/>') });
      i = j;
      isFirstContent = false;
      continue;
    }

    // 图片
    const imgMatch = trimmed.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
    if (imgMatch) {
      nodes.push({ type: 'image', content: '', alt: imgMatch[1], src: imgMatch[2] });
      i++;
      isFirstContent = false;
      continue;
    }

    // 无序列表
    const ulMatch = trimmed.match(/^[-*+]\s+(.+)$/);
    if (ulMatch) {
      nodes.push({ type: 'listItem', content: ulMatch[1], ordered: false });
      i++;
      isFirstContent = false;
      continue;
    }

    // 有序列表
    const olMatch = trimmed.match(/^\d+\.\s+(.+)$/);
    if (olMatch) {
      nodes.push({ type: 'listItem', content: olMatch[1], ordered: true });
      i++;
      isFirstContent = false;
      continue;
    }

    // --- 纯文本智能处理 ---

    // 第一行且较短 → 大标题
    if (isFirstContent && trimmed.length <= 40) {
      nodes.push({ type: 'title', content: trimmed });
      i++;
      isFirstContent = false;
      continue;
    }
    isFirstContent = false;

    // 段落：合并连续文本行（空行分隔段落）
    const paraLines: string[] = [trimmed];
    let j = i + 1;
    while (j < lines.length) {
      const nextTrimmed = lines[j].trim();
      if (nextTrimmed === '') break;
      if (/^(#{1,6}\s|>|-{3,}|\*{3,}|```|[-*+]\s|\d+\.\s|!\[)/.test(nextTrimmed)) break;
      paraLines.push(nextTrimmed);
      j++;
    }
    nodes.push({ type: 'paragraph', content: paraLines.join('<br/>') });
    i = j;
  }

  return nodes;
}

// ===== 渲染器 =====

/**
 * 渲染公众号排版 HTML
 * 
 * 核心规范：
 * - 全部使用 section/p/span 标签（公众号标准）
 * - 所有样式内联（公众号会过滤 class 和 style 标签）
 * - 使用嵌套 section 实现标题装饰
 * - 排版规则参数控制字号/行距/字间距/段间距/对齐
 */
export function renderMarkdownToWechat(
  text: string,
  themeName: string = 'default',
  titleStyleId: string = 'underline',
  dividerStyleId: string = 'line',
  layoutRulesId: string = 'comfortable',
  highlightChars: number = 0,
  customFontSize: number = 0,
  images: string[] = [],
  customParagraphSpacing: number = 0,
  imageIntervalChars: number = 0,
  imageMaxCount: number = 3,
  trackId: string = '',
  boldText: boolean = false,
): string {
  if (!text || !text.trim()) return '';

  // 赛道模板：如果有 trackId，读取分段策略参数
  const trackPreset = trackId ? TRACK_PRESETS.find(t => t.id === trackId) : null;
  const shortSentenceThreshold = trackPreset ? trackPreset.shortSentenceThreshold : 0;
  const textIndent = trackPreset ? trackPreset.textIndent : 0;

  const theme = wechatThemes.find(t => t.id === themeName) || wechatThemes[0];
  const titlePreset = TITLE_STYLES.find(s => s.id === titleStyleId) || TITLE_STYLES[0];
  const dividerPreset = DIVIDER_STYLES.find(d => d.id === dividerStyleId) || DIVIDER_STYLES[0];
  const rulesPreset = LAYOUT_RULES.find(r => r.id === layoutRulesId) || LAYOUT_RULES[0];
  const rules = { ...rulesPreset.rules };
  // 赛道模板的首行缩进
  if (textIndent > 0) rules.textIndent = textIndent;
  // 独立段间距控制：customParagraphSpacing > 0 时覆盖排版规则中的段间距
  if (customParagraphSpacing > 0) rules.paragraphSpacing = customParagraphSpacing;

  // 独立字号控制：customFontSize > 0 时覆盖排版规则中的字号
  const fontSize = customFontSize > 0 ? customFontSize : rules.fontSize;

  const nodes = parseContent(text);
  const htmlParts: string[] = [];

  // 段间距：直接使用排版规则值，不再额外放大
  const paragraphMargin = rules.paragraphSpacing;

  // 4行阈值：15px字号 × 约16字/行 ≈ 64字，统一用60字判断
  const FOUR_LINE_CHARS = 60;

  // 分隔线是否关闭
  const dividerDisabled = dividerStyleId === 'none';

  // 分隔线样式：极简间距，仅用2px分隔（分隔线关闭时返回空）
  const microDivider = (t: WechatTheme) =>
    dividerDisabled ? '' :
    `<section style="margin:2px 0;text-align:center;">` +
    `<section style="display:inline-block;width:30px;height:1px;background:${t.primary}44;border-radius:1px;"></section>` +
    `</section>`;

  // 段落内样式（含首行缩进、粗体）
  const indentStyle = (rules.textIndent && rules.textIndent > 0) ? `text-indent:${rules.textIndent}em;` : '';
  // 粗体文字：用<b>标签包裹内容，微信会切换到真正的粗体字体（不是font-weight伪粗）
  const boldWrap = (html: string) => boldText ? `<b>${html}</b>` : html;
  // <p> 上写字号应对草稿API；<span> 上加 !important 应对编辑器覆盖，双保险
  const pStyleBase = `margin:0;line-height:${rules.lineHeight};color:${theme.textColor};font-size:${fontSize}px;letter-spacing:${rules.letterSpacing}px;text-align:${rules.textAlign};${indentStyle}`;
  const textStyleBase = `color:${theme.textColor};font-size:${fontSize}px !important;`;

  // 段落计数器（用于标题降级等场景）
  let paragraphCount = 0;

  // 图片插入逻辑：按字数间隔插图
  // 累计可见字数 → 达到 imageIntervalChars → 找句号 → 句号后插图 → 计数清零
  // 最多插 imageMaxCount 张；文章不够长自然停止
  let charsSinceLastImage = 0; // 自上次插图以来的累计字数
  let imagesInserted = 0;       // 已插入图片数量
  let pendingImageInsert = false; // 是否需要在下一个句号后插图

  // 准备图片队列（封面图在队列最前面，按正常规则插入）
  const imageQueue = [...images];

  // 尝试在文本中找到句号位置并插图
  // 返回值：{ beforeText, afterText } 在句号处切割
  const tryInsertAtSentenceEnd = (html: string): { before: string; after: string; inserted: boolean } => {
    if (!pendingImageInsert || imagesInserted >= imageMaxCount || imageQueue.length === 0) {
      return { before: html, after: '', inserted: false };
    }

    // 找句号（。！？）的位置 —— 在HTML标签外查找
    const SENTENCE_END = /[。！？]/;
    let i = 0;
    let inTag = false;
    let endPos = -1;

    while (i < html.length) {
      if (html[i] === '<') { inTag = true; i++; continue; }
      if (html[i] === '>' && inTag) { inTag = false; i++; continue; }
      if (inTag) { i++; continue; }

      if (SENTENCE_END.test(html[i])) {
        endPos = i + 1; // 句号后面
        break;
      }
      i++;
    }

    if (endPos === -1) {
      // 这段文字没有句号，不插图，继续累计
      return { before: html, after: '', inserted: false };
    }

    // 在句号后插入图片
    const before = html.slice(0, endPos);
    const after = html.slice(endPos);
    const imgUrl = imageQueue.shift()!;
    const imageHtml =
      `<section style="margin:${paragraphMargin}px 0;text-align:center;">` +
      `<img src="${imgUrl}" alt="" style="max-width:100%;border-radius:4px;" />` +
      `</section>`;

    imagesInserted++;
    charsSinceLastImage = 0;
    pendingImageInsert = false;

    return { before, after: imageHtml + after, inserted: true };
  };

  // 计算可见字数（排除HTML标签）
  const countVisibleChars = (html: string): number => {
    return html.replace(/<[^>]*>/g, '').replace(/\s/g, '').length;
  };

  for (const node of nodes) {
    const fmtContent = inlineFormat(node.content, theme.primary);

    // 辅助函数：检查是否需要插图，并在句号后插入
    // 返回处理后的 HTML
    const processImageInsert = (html: string): string => {
      if (imageIntervalChars <= 0 || imagesInserted >= imageMaxCount || imageQueue.length === 0) {
        // 不插图模式：只累计字数
        charsSinceLastImage += countVisibleChars(html);
        return html;
      }

      // 累计字数
      charsSinceLastImage += countVisibleChars(html);

      // 检查是否达到插图阈值
      if (charsSinceLastImage >= imageIntervalChars && !pendingImageInsert) {
        pendingImageInsert = true;
      }

      if (pendingImageInsert) {
        const result = tryInsertAtSentenceEnd(html);
        if (result.inserted) {
          return result.before + result.after;
        }
        // 没找到句号，继续等
      }

      return html;
    };

    switch (node.type) {
      case 'title': {
        if (titlePreset.id === 'none') {
          // 关闭标题样式时，将标题内容作为普通段落渲染
          paragraphCount++;
          let pHtml = `<p style="${pStyleBase}"><span style="${textStyleBase}">${boldWrap(highlightChars > 0 ? highlightFirstSentence(fmtContent, 0, theme.primary) : fmtContent)}</span></p>`;
          pHtml = processImageInsert(pHtml);
          htmlParts.push(pHtml);
          htmlParts.push(`<section style="height:${paragraphMargin}px;"></section>`);
        } else {
          htmlParts.push(titlePreset.renderH1(fmtContent, theme, fontSize));
        }
        break;
      }

      case 'h2': {
        if (titlePreset.id === 'none') {
          paragraphCount++;
          let pHtml = `<p style="${pStyleBase}"><span style="${textStyleBase}">${boldWrap(highlightChars > 0 ? highlightFirstSentence(fmtContent, 0, theme.primary) : fmtContent)}</span></p>`;
          pHtml = processImageInsert(pHtml);
          htmlParts.push(pHtml);
          htmlParts.push(`<section style="height:${paragraphMargin}px;"></section>`);
        } else {
          htmlParts.push(titlePreset.renderH2(fmtContent, theme, fontSize));
        }
        break;
      }

      case 'h3': {
        if (titlePreset.id === 'none') {
          paragraphCount++;
          let pHtml = `<p style="${pStyleBase}"><span style="${textStyleBase}">${boldWrap(highlightChars > 0 ? highlightFirstSentence(fmtContent, 0, theme.primary) : fmtContent)}</span></p>`;
          pHtml = processImageInsert(pHtml);
          htmlParts.push(pHtml);
          htmlParts.push(`<section style="height:${paragraphMargin}px;"></section>`);
        } else {
          htmlParts.push(titlePreset.renderH3(fmtContent, theme, fontSize));
        }
        break;
      }

      case 'paragraph': {
        // 按句号拆分句子，每个句号 = 一个"句子单元"
        const rawSentences = splitIntoSentences(fmtContent);

        // 赛道感知的分段策略：
        // 1. 如果 shortSentenceThreshold > 0：短句（≤阈值字数+以句号结尾）独立成段
        // 2. 否则使用原来的4行合并规则
        const groups: string[] = [];
        // 记录每个group是否是短句组（用于渲染时区分间距和分隔线）
        const groupIsShort: boolean[] = [];

        if (shortSentenceThreshold > 0) {
          // ─── 赛道模式：短句独立 + 长句4行合并 ───
          let currentGroup: string[] = [];
          let currentChars = 0;
          let nextSentenceStartsNewGroup = false;

          for (const sentence of rawSentences) {
            const sentenceChars = sentence.replace(/<[^>]*>/g, '').replace(/\s/g, '').length;
            const isShortSentence = sentenceChars > 0 && sentenceChars <= shortSentenceThreshold;

            if (isShortSentence) {
              // 短句：先把当前组收尾，然后短句独立成段
              if (currentGroup.length > 0) {
                groups.push(currentGroup.join(''));
                groupIsShort.push(false);
                currentGroup = [];
                currentChars = 0;
              }
              groups.push(sentence);
              groupIsShort.push(true);
              // 标记下一句是长句的起点，强制独立成段（不清空currentGroup但标记）
              nextSentenceStartsNewGroup = true;
            } else {
              // 长句：按4行规则合并
              currentGroup.push(sentence);
              currentChars += sentenceChars;

              if (currentChars >= FOUR_LINE_CHARS) {
                groups.push(currentGroup.join(''));
                groupIsShort.push(false);
                currentGroup = [];
                currentChars = 0;
              }
            }
          }
          // 剩余不足4行的长句，合并到最后一个组
          if (currentGroup.length > 0) {
            const remainText = currentGroup.join('');
            if (groups.length > 0) {
              groups[groups.length - 1] += remainText;
            } else {
              groups.push(remainText);
              groupIsShort.push(false);
            }
          }
        } else {
          // ─── 经典模式：4行合并规则（原逻辑不变）───
          let currentGroup: string[] = [];
          let currentChars = 0;

          for (const sentence of rawSentences) {
            currentGroup.push(sentence);
            currentChars += sentence.replace(/<[^>]*>/g, '').replace(/\s/g, '').length;

            if (currentChars >= FOUR_LINE_CHARS) {
              groups.push(currentGroup.join(''));
              groupIsShort.push(false);
              currentGroup = [];
              currentChars = 0;
            }
          }
          if (currentGroup.length > 0) {
            const remainText = currentGroup.join('');
            if (groups.length > 0) {
              groups[groups.length - 1] += remainText;
            } else {
              groups.push(remainText);
              groupIsShort.push(false);
            }
          }
        }

        // 渲染每个组为独立段落
        for (let gi = 0; gi < groups.length; gi++) {
          const groupHtml = groups[gi];

          // 短句判断只在有短句模式的赛道生效
          // 无短句模式的赛道，所有段落统一按正常逻辑处理
          const isShort = shortSentenceThreshold > 0 ? (groupIsShort[gi] || false) : false;
          const nextIsShort = shortSentenceThreshold > 0 && gi < groups.length - 1 ? (groupIsShort[gi + 1] || false) : false;

          // 对每个组应用首句高亮
          // 整句高亮只在有短句模式的赛道（如情感故事）生效
          // 无短句模式的赛道（如营销卖货、财经）统一用首句高亮
          let highlightedHtml: string;
          if (isShort && highlightChars > 0) {
            // 有短句模式的赛道：短句整句高亮
            highlightedHtml = `<span style="color:${theme.primary};">${groupHtml}</span>`;
          } else if (shortSentenceThreshold > 0) {
            // 有短句模式的赛道：长句不高亮（短句高亮已足够区分节奏）
            highlightedHtml = groupHtml;
          } else if (highlightChars > 0) {
            // 无短句模式的赛道：所有句子统一首句高亮
            highlightedHtml = highlightFirstSentence(groupHtml, 0, theme.primary);
          } else {
            highlightedHtml = groupHtml;
          }

          // 处理图片插入（在句号后插图）
          let pHtml = `<p style="${pStyleBase}"><span style="${textStyleBase}">${boldWrap(highlightedHtml)}</span></p>`;
          pHtml = processImageInsert(pHtml);
          htmlParts.push(pHtml);

          // 段间距策略：
          // - 连续短句之间：1/3间距（紧凑节奏）
          // - 短句→长段落 / 长段落→短句：1/2间距（过渡）
          // - 长段落→长段落：正常间距
          let margin: number;
          if (isShort && nextIsShort) {
            margin = Math.max(Math.round(paragraphMargin / 3), 4);
          } else if (isShort || nextIsShort) {
            margin = Math.max(Math.round(paragraphMargin / 2), 6);
          } else {
            margin = paragraphMargin;
          }
          htmlParts.push(`<section style="height:${margin}px;"></section>`);

          paragraphCount++;

          // 分隔线策略：
          // - 连续短句之间：不插（保持节奏连贯）
          // - 短句↔长段落之间：不插（过渡自然）
          // - 长段落→长段落之间：插分隔线
          const shouldAddDivider = gi < groups.length - 1 && !dividerDisabled && !isShort && !nextIsShort;
          if (shouldAddDivider) {
            htmlParts.push(microDivider(theme));
          }
        }
        break;
      }

      case 'quote':
        htmlParts.push(
          `<section style="margin:${paragraphMargin}px 0;padding:14px 18px;background:${theme.primaryLight};border-left:3px solid ${theme.primary};border-radius:0 8px 8px 0;">` +
          `<p style="margin:0;line-height:${rules.lineHeight};letter-spacing:${rules.letterSpacing}px;text-align:${rules.textAlign};font-weight:500;"><span style="color:${theme.primary};font-size:${fontSize - 1}px !important;">${fmtContent}</span></p>` +
          `</section>`
        );
        break;

      case 'divider':
        htmlParts.push(dividerPreset.render(theme));
        break;

      case 'listItem': {
        const bullet = node.ordered ? '' : '• ';
        htmlParts.push(
          `<p style="margin:${paragraphMargin / 2}px 0;line-height:${rules.lineHeight};letter-spacing:${rules.letterSpacing}px;text-align:${rules.textAlign};padding-left:8px;"><span style="color:${theme.textColor};font-size:${fontSize}px !important;">${bullet}${fmtContent}</span></p>`
        );
        break;
      }

      case 'codeBlock':
        htmlParts.push(
          `<section style="margin:${rules.paragraphSpacing}px 0;padding:14px;background:${theme.primaryLight};border-radius:6px;overflow-x:auto;">` +
          `<p style="margin:0;font-size:13px;line-height:1.6;color:${theme.textColor};font-family:monospace;white-space:pre-wrap;word-break:break-all;">${node.content.replace(/</g, '&lt;').replace(/>/g, '&gt;')}</p>` +
          `</section>`
        );
        break;

      case 'image':
        htmlParts.push(
          `<section style="margin:${rules.paragraphSpacing}px 0;text-align:center;">` +
          `<img src="${node.src}" alt="${node.alt || ''}" style="max-width:100%;border-radius:4px;" />` +
          `</section>`
        );
        break;
    }
  }

  return `<section style="padding:24px 12px;background:${theme.bg};">${htmlParts.join('\n')}</section>`;
}

/** renderMarkdown alias - simple HTML render for preview */
export function renderMarkdown(md: string): string {
  return renderMarkdownToHTML(md);
}

// ===== SSE流式读取 =====

/** SSE事件数据接口 */
export interface SSEEvent {
  data: string;
  event?: string;
}

/**
 * 可复用异步生成器，统一SSE流读取
 * 支持自定义模型(useAuth=true时附带JWT)
 * 内含FrontendDelayBuffer延迟yield+累积错误检测
 */
export async function* readSSEStream(
  url: string,
  options: {
    body?: Record<string, unknown>;
    method?: string;
    useAuth?: boolean;
  } = {}
): AsyncGenerator<string, void, unknown> {
  const { body, method = 'POST', useAuth = true } = options;

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    'Accept': 'text/event-stream',
  };

  if (useAuth) {
    const token = typeof window !== 'undefined' ? localStorage.getItem('gangge_token') : null;
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
  }

  const response = await fetch(url, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(sanitizeSSEError(text));
  }

  const reader = response.body?.getReader();
  if (!reader) throw new Error('无法读取响应流');

  const decoder = new TextDecoder();
  let buffer = '';
  // 延迟缓冲：累积几个chunk再yield，防止错误信息被部分输出
  let delayBuffer: string[] = [];
  const DELAY_SIZE = 3;

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') {
            // 刷出缓冲区剩余
            for (const chunk of delayBuffer) {
              yield chunk;
            }
            delayBuffer = [];
            return;
          }

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              throw new Error(sanitizeSSEError(parsed.error));
            }
            const content = parsed.choices?.[0]?.delta?.content || parsed.content || '';
            if (content) {
              delayBuffer.push(content);
              // 累积检测：检查缓冲区是否有可疑错误模式
              if (delayBuffer.length >= DELAY_SIZE) {
                const combined = delayBuffer.join('');
                // 检测可能的错误泄露
                if (looksLikeError(combined)) {
                  delayBuffer = [];
                  throw new Error('生成过程出现异常，请重试');
                }
                // 正常：yield最早的chunk
                yield delayBuffer.shift()!;
              }
            }
          } catch (e) {
            if (e instanceof Error && e.message.includes('生成过程出现异常')) {
              throw e;
            }
            // 非JSON行，可能是纯文本内容
            if (data.trim()) {
              delayBuffer.push(data);
              if (delayBuffer.length >= DELAY_SIZE) {
                yield delayBuffer.shift()!;
              }
            }
          }
        }
      }
    }

    // 流结束，刷出剩余
    for (const chunk of delayBuffer) {
      yield chunk;
    }
  } finally {
    reader.releaseLock();
  }
}

/** 检测文本是否像错误信息 */
function looksLikeError(text: string): boolean {
  const errorPatterns = [
    /error\s*:/i,
    /exception/i,
    /traceback/i,
    /stack\s*trace/i,
    /unauthorized/i,
    /forbidden/i,
    /api[_-]?key/i,
    /token.*invalid/i,
  ];
  return errorPatterns.some(p => p.test(text));
}

/** 清理SSE错误信息，防止泄露内部信息 */
export function sanitizeSSEError(error: string): string {
  // 移除路径、API Key等敏感信息
  return error
    .replace(/\/[\w/.-]+\/(api|src|node_modules)[\w/.-]*/g, '[path]')
    .replace(/sk-[a-zA-Z0-9]{20,}/g, '[key]')
    .replace(/Bearer\s+\S+/g, '[token]')
    .replace(/api[_-]?key['":\s]*\S+/gi, '[key-redacted]')
    .slice(0, 200); // 限制长度
}

/** 清理UI层错误信息 */
export function sanitizeUIError(error: string): string {
  return error
    .replace(/https?:\/\/\S+/g, '[url]')
    .replace(/\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/g, '[ip]')
    .slice(0, 100);
}

// ===== 字数统计 =====

/** 中文+英文混合字数统计 */
export function countWords(text: string): number {
  if (!text) return 0;
  // 中文字符
  const chineseChars = (text.match(/[\u4e00-\u9fff]/g) || []).length;
  // 英文单词
  const cleaned = text.replace(/[\u4e00-\u9fff]/g, ' ');
  const englishWords = cleaned.split(/\s+/).filter(w => w.length > 0 && /[a-zA-Z0-9]/.test(w)).length;
  return chineseChars + englishWords;
}

// ===== 日期格式化 =====

/** 友好日期格式化 */
export function formatDate(dateStr: string): string {
  if (!dateStr) return '';
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (minutes < 1) return '刚刚';
  if (minutes < 60) return `${minutes}分钟前`;
  if (hours < 24) return `${hours}小时前`;
  if (days < 7) return `${days}天前`;

  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });
}
