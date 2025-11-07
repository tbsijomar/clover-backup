/**
 * TypeScript types for Project Clover Admin Console
 * Based on backend API schemas
 */

// ==================== Enums ====================

export const UserRole = {
  ADMIN: "admin",
  FC: "fc",
  DEVELOPER: "developer",
} as const;

export type UserRole = (typeof UserRole)[keyof typeof UserRole];

export const UserStatus = {
  ACTIVE: "active",
  INACTIVE: "inactive",
  PENDING: "pending",
} as const;

export type UserStatus = (typeof UserStatus)[keyof typeof UserStatus];

export const ServiceStatus = {
  UP: "UP",
  DEGRADED: "DEGRADED",
  DOWN: "DOWN",
} as const;

export type ServiceStatus = (typeof ServiceStatus)[keyof typeof ServiceStatus];

export const TestStatus = {
  PENDING: "pending",
  RUNNING: "running",
  PASSED: "passed",
  FAILED: "failed",
  ERROR: "error",
} as const

export type TestStatus = (typeof TestStatus)[keyof typeof TestStatus];

// ==================== User Types ====================

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: UserRole;
  status: UserStatus;
  lark_user_id: string | null;
  lark_department: string | null;
  lark_job_title: string | null;
  created_at: string;
  last_login: string | null;
}

export interface UserCreate {
  email: string;
  full_name?: string;
  password: string;
  role: UserRole;
}

export interface UserUpdate {
  full_name?: string;
  role?: UserRole;
  status?: UserStatus;
}

export interface UserInvite {
  email: string;
  full_name?: string;
  role: UserRole;
}

export interface UserListResponse {
  users: User[];
  total: number;
  page: number;
  page_size: number;
}

// ==================== Authentication Types ====================

export interface LoginRequest {
  email: string;
  password: string;
  remember_me: boolean;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface RefreshTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface ForgotPasswordRequest {
  email: string;
}

export interface ResetPasswordRequest {
  token: string;
  new_password: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface MessageResponse {
  message: string;
  success?: boolean;
}

// ==================== Dashboard Types ====================

export interface SystemOverview {
  active_users_24h: number;
  total_queries_24h: number;
  avg_response_time_ms: number;
  total_conversations: number;
  total_test_runs: number;
  total_documents: number;
}

export interface ServiceHealth {
  name: string;
  status: ServiceStatus;
  last_heartbeat: string | null;
  latency_p50_ms: number | null;
  latency_p95_ms: number | null;
  latency_p99_ms: number | null;
  error_rate: number | null;
  message: string | null;
}

export interface DashboardResponse {
  system_overview: SystemOverview;
  services: ServiceHealth[];
  timestamp: string;
}

// ==================== Audit Log Types ====================

export interface AuditLog {
  id: number;
  user_id: number | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  details: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}

export interface AuditLogListResponse {
  logs: AuditLog[];
  total: number;
  page: number;
  page_size: number;
}

// ==================== Test Run Types ====================

export interface TestRun {
  id: number;
  user_id: number | null;
  conversation_id: number | null;
  test_name: string;
  status: TestStatus;
  execution_time_ms: number | null;
  created_at: string;
  completed_at: string | null;
}

export interface TestRunListResponse {
  test_runs: TestRun[];
  total: number;
  page: number;
  page_size: number;
}

// ==================== Error Types ====================

export interface APIError {
  detail: string;
  error_code?: string;
  timestamp: string;
  errors?: Array<{
    field: string;
    message: string;
    type: string;
  }>;
}

// ==================== Knowledge Base Types ====================

export const FileStatus = {
  PENDING: "pending",
  PARSING: "parsing",
  CHUNKING: "chunking",
  EXTRACTING_METADATA: "extracting_metadata",
  EMBEDDING: "embedding",
  STORING: "storing",
  COMPLETED: "completed",
  FAILED: "failed",
} as const;

export type FileStatus = (typeof FileStatus)[keyof typeof FileStatus];

export const SystemType = {
  PEOPLENAVEX: "PeopleNaveeX",
  SAP_B1: "SAP B1",
  CUSTOM: "Custom"
} as const;

export type SystemType = (typeof SystemType)[keyof typeof SystemType];

export const ModuleType = {
  PAYROLL: "Payroll",
  GL: "GL",
  AR: "AR",
  AP: "AP",
  HR: "HR",
  CUSTOM: "Custom"
} as const;

export type ModuleType = (typeof ModuleType)[keyof typeof ModuleType];

export interface DocumentMetadata {
  tags?: string[];
}

export interface UploadFileResponse {
  job_id: string;
  filename: string;
  file_path: string;
  status: FileStatus;
  message: string;
}

export interface IngestionJobRequest {
  job_id: string;
  collection_name: string;
  user_role?: string;
  additional_metadata?: DocumentMetadata;
}

export interface IngestionJobResponse {
  job_id: string;
  status: FileStatus;
  message: string;
  files_processed: number;
  chunks_created: number;
  documents_stored: number;
  errors: string[];
}

export interface IngestionJobStatus {
  job_id: string;
  status: FileStatus;
  files: Array<{
    filename: string;
    file_path: string;
  }>;
  progress: Record<string, unknown>;
  created_at: string;
  completed_at: string | null;
  error: string | null;
}

export interface DocIngestJob {
  id: string;
  filename: string;
  file_size_bytes: number | null;
  format: string | null;
  metadata: DocumentMetadata | null;
  status: FileStatus;
  chunks_total: number | null;
  chunks_processed: number | null;
  chromadb_collection: string | null;
  lark_base_record_id: string | null;
  error_message: string | null;
  created_by: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface CollectionStats {
  collection_name: string;
  document_count: number;
  metadata: Record<string, unknown>;
}

// ==================== GitHub Ingestion Types ====================

export interface GitHubIngestionRequest {
  repo_url: string;
  collection_name: string;
  exclude_patterns?: string[];
  include_patterns?: string[];
  branch?: string;
  max_file_size?: number;
  metadata_tags?: string[];
  user_role?: string;
}

export interface GitHubIngestionResponse {
  job_id: string;
  repo_url: string;
  status: FileStatus;
  message: string;
  repository_name?: string;
  files_analyzed?: number;
  chunks_created?: number;
  documents_stored?: number;
}

// ==================== Context Types ====================

export interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string, rememberMe: boolean) => Promise<void>;
  logout: () => Promise<void>;
  refreshToken: () => Promise<void>;
}
