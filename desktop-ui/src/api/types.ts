/**
 * 账号智慧大脑 — TypeScript 类型定义
 *
 * 涵盖：账号、博主、文章、碎片、技能包、词共现图谱、筛选规则、监控任务
 */

// ===== 通用 =====

export type Platform = "douyin" | "wechat";
export type ProcessingStatus = "pending" | "running" | "done" | "failed" | "skipped" | "low_quality";

/** API 统一响应格式 */
export interface ApiResponse<T> {
  code: number;
  data: T;
  message: string;
}

/** 分页响应 */
export interface PagedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

/** 任务进度（采集/拆解/生成等异步任务） */
export interface TaskProgress {
  task_id: string;
  kind: string;
  status: "pending" | "running" | "done" | "failed";
  stage: string;
  progress: number; // 0~100
  message: string;
  error: string;
  result?: unknown;
  created_at: string;
  updated_at: string;
}

// ===== 账号 =====

export interface UserAccount {
  id: string;
  name: string;
  platform: Platform;
  description: string;
  db_path: string;
  settings: Record<string, unknown>;
  ai_worker_count: number;
  fragment_count: number;
  created_at: string;
  updated_at: string;
}

export interface AccountStats {
  ai_worker_count: number;
  article_count: number;
  fragment_count: number;
  skillpack_count: number;
  db_path: string;
}

export interface CreateAccountInput {
  name: string;
  platform: Platform;
  description?: string;
}

export interface UpdateAccountInput {
  name?: string;
  platform?: Platform;
  description?: string;
  settings?: Record<string, unknown>;
}

// ===== 博主（AI 员工） =====

export interface Blogger {
  id: string;
  name: string;
  platform: Platform;
  profile_url: string;
  avatar_url: string;
  follower_count: number;
  video_count: number;
  fragment_count: number;
  skillpack_count: number;
  enabled: boolean;
  created_at: string;
  updated_at: string;
}

// ===== 文章/视频 =====

export interface Article {
  id: string;
  blogger_id: string;
  title: string;
  content: string;
  source_url: string;
  cover_url: string;
  duration_sec: number;
  like_count: number;
  comment_count: number;
  favorite_count: number;
  share_count: number;
  is_filtered: boolean;
  filter_reason: string;
  is_burst: boolean;
  is_extracted: boolean;
  source_id?: string;
  platform?: Platform;
  transcript?: string;
  transcript_status?: ProcessingStatus;
  transcript_error?: string;
  download_status?: ProcessingStatus;
  download_error?: string;
  local_media_path?: string;
  local_audio_path?: string;
  comment_status?: ProcessingStatus;
  comment_error?: string;
  comment_collected_at?: string;
  created_at: string;
  updated_at: string;
}

export interface CollectionRun {
  id: string;
  account_id: string;
  blogger_id: string;
  kind: string;
  status: "pending" | "running" | "done" | "failed" | "canceled";
  stage: string;
  progress: number;
  message: string;
  error: string;
  input_url: string;
  stats: Record<string, number>;
  created_at: string;
  updated_at: string;
  finished_at: string;
}

export interface CollectionRunItem {
  id: string;
  run_id: string;
  article_id: string;
  source_url: string;
  download_status: ProcessingStatus;
  transcript_status: ProcessingStatus;
  comment_status: ProcessingStatus;
  fragment_status: ProcessingStatus;
  error: string;
  updated_at: string;
}

export interface CommentTerm {
  id: string;
  blogger_id: string;
  article_id?: string | null;
  term: string;
  term_type: "high_freq" | "pain_point" | "question_word";
  frequency: number;
  weight: number;
  examples: string[];
  created_at: string;
}

// ===== 碎片 =====

export type FragmentType =
  | "hook"
  | "golden_quote"
  | "pain_point"
  | "associated_word"
  | "high_freq_word"
  | "emotion_trigger"
  | "closing_hook"
  | "conflict_pattern"
  | "viewpoint"
  | "essence_summary";

export interface Fragment {
  id: string;
  article_id: string;
  blogger_id: string;
  fragment_type: FragmentType;
  type_label: string;
  content: string;
  source_title: string;
  tags: string[];
  score?: number;
  created_at: string;
}

// ===== 技能包 =====

export interface SkillPack {
  id: string;
  blogger_id: string;
  name: string;
  template_type: string;
  summary: string;
  content?: string;
  style_dimensions: Record<string, unknown>;
  story_core: Record<string, unknown>;
  title_patterns: string[];
  writing_rules: string[];
  format_prompt: string;
  source_article_ids: string[];
  created_at: string;
  updated_at: string;
}

// ===== 词共现图谱 =====

export interface WordNode {
  word: string;
  frequency: number;
  weight: number;
}

export interface CoOccurrence {
  id: string;
  word_a: string;
  word_b: string;
  count: number;
  strength: number;
}

export interface WordGraph {
  nodes: WordNode[];
  edges: CoOccurrence[];
}

// ===== 筛选规则 =====

export interface FilterRule {
  id: string;
  name: string;
  field: string;
  operator: string;
  value: unknown;
  enabled: boolean;
}

// ===== 监控任务 =====

export interface MonitorTask {
  id: string;
  account_id: string;
  blogger_id: string;
  task_type: string;
  cron_expr: string;
  enabled: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
  created_at: string;
  updated_at: string;
}

// ===== 知识图谱 =====

export interface BlindSpot {
  word_a: string;
  word_b: string;
  gap_score: number;
  suggestion: string;
}

// ===== 创作辅助 =====

export interface InjectedFragments {
  hooks: Fragment[];
  quotes: Fragment[];
  pain_points: Fragment[];
}

export interface GeneratedContent {
  content: string;
  score: number;
  skillpack: SkillPack;
  injected_fragments: InjectedFragments;
}

export interface DeflavorResult {
  original: string;
  processed: string;
  diff: string;
}

export interface ContentScore {
  score: number;
  dimensions: Record<string, number>;
}

export interface AppSettings {
  deepseek_api_key: string;
  has_deepseek_api_key: boolean;
  deepseek_base_url: string;
  default_model: string;
  collect_min_likes: number;
  collect_burst_likes: number;
  asr_provider: string;
  asr_api_key: string;
  has_asr_api_key: boolean;
  asr_base_url: string;
  asr_model: string;
  asr_language: string;
  asr_max_file_mb: number;
  comment_limit_default: number;
  comment_limit_burst: number;
  comment_limit_low_engagement: number;
}
