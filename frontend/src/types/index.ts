export interface Project {
  id: string;
  name: string;
  platform: 'github' | 'gitlab' | 'gitee';
  repo_url: string;
  config_path: string;
  active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Contributor {
  id: string;
  project_id: string;
  username: string;
  trust_level: 'newcomer' | 'active' | 'core';
  preferred_language: string;
  total_prs: number;
  merged_prs: number;
  avg_review_rounds: number;
}

export interface PullRequest {
  id: string;
  project_id: string;
  platform_pr_id: string;
  title: string;
  description: string | null;
  author_id: string;
  source_branch: string;
  target_branch: string;
  status: 'open' | 'reviewing' | 'approved' | 'blocked' | 'merged' | 'closed';
}

export interface ReviewComment {
  id: string;
  review_id: string;
  agent_name: string;
  severity: 'blocker' | 'warning' | 'suggestion';
  file_path: string | null;
  line_start: number | null;
  line_end: number | null;
  title: string;
  body: string;
  suggestion_code: string | null;
  resolved: boolean;
}

export interface Review {
  id: string;
  pull_request_id: string;
  commit_sha: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  trigger_type: 'pr_create' | 'pr_update' | 'comment';
  summary: string | null;
  blocked: boolean;
  started_at: string;
  completed_at: string | null;
  comments: ReviewComment[];
}

export interface DashboardOverview {
  total_projects: number;
  total_prs: number;
  total_reviews: number;
  active_blockers: number;
}
