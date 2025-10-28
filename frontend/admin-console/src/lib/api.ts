/**
 * API service layer for Project Clover Admin Console
 * Handles all HTTP requests to the backend API
 */

import type {
  LoginRequest,
  LoginResponse,
  RefreshTokenRequest,
  RefreshTokenResponse,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  ChangePasswordRequest,
  MessageResponse,
  User,
  UserCreate,
  UserUpdate,
  UserInvite,
  UserListResponse,
  DashboardResponse,
  ServiceHealth,
  AuditLogListResponse,
  APIError,
} from "./types";

// API configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:7010";
const API_PREFIX = "/api";

// Token storage keys
const ACCESS_TOKEN_KEY = "access_token";
const REFRESH_TOKEN_KEY = "refresh_token";
const USER_STORAGE_KEY = "current_user";

export function setStoredUser(user: User | null): void {
  if (typeof window === "undefined") {
    return;
  }

  if (user === null) {
    window.localStorage.removeItem(USER_STORAGE_KEY);
    return;
  }

  window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
}

export function getStoredUser(): User | null {
  if (typeof window === "undefined") {
    return null;
  }

  const stored = window.localStorage.getItem(USER_STORAGE_KEY);
  if (!stored) {
    return null;
  }

  try {
    return JSON.parse(stored) as User;
  } catch {
    window.localStorage.removeItem(USER_STORAGE_KEY);
    return null;
  }
}


/**
 * Get stored access token
 */
export function getAccessToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  return window.localStorage.getItem(ACCESS_TOKEN_KEY);
}

/**
 * Get stored refresh token
 */
export function getRefreshToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  return window.localStorage.getItem(REFRESH_TOKEN_KEY);
}

/**
 * Store tokens
 */
export function setTokens(accessToken: string, refreshToken: string): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  window.localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

/**
 * Clear stored tokens
 */
export function clearTokens(): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.removeItem(ACCESS_TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_TOKEN_KEY);
  window.localStorage.removeItem(USER_STORAGE_KEY);
  window.dispatchEvent(new Event("auth:tokens-cleared"));
}

/**
 * API error class
 */
export class ApiError extends Error {
  status: number;
  data: APIError;

  constructor(status: number, data:APIError) {
    super(data.detail);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

function normalizeHeaders(init?: HeadersInit): Record<string, string> {
  if (!init) {
    return {};
  }

  if (typeof Headers !== "undefined" && init instanceof Headers) {
    const result: Record<string, string> = {};
    init.forEach((value, key) => {
      result[key] = value;
    });
    return result;
  }

  if (Array.isArray(init)) {
    return Object.fromEntries(init);
  }

  // At this point, init must be Record<string, string>
  return { ...(init as Record<string, string>) };
}

/**
 * Make HTTP request with auth token and automatic token refresh
 */
async function request<T>(
  endpoint: string,
  options: RequestInit = {},
  isRetry = false
): Promise<T> {
  const url = `${API_BASE_URL}${API_PREFIX}${endpoint}`;
  const accessToken = getAccessToken();

  const headers = normalizeHeaders(options.headers);
  const body = options.body;
  const hasBody = body !== undefined && body !== null;
  const isFormData = hasBody && typeof FormData !== "undefined" && body instanceof FormData;

  if (hasBody && !isFormData) {
    const hasContentType = Object.keys(headers).some(
      (key) => key.toLowerCase() === "content-type"
    );

    if (!hasContentType) {
      headers["Content-Type"] = "application/json";
    }
  }

  if (accessToken) {
    for (const key of Object.keys(headers)) {
      if (key.toLowerCase() === "authorization") {
        delete headers[key];
      }
    }

    headers.Authorization = `Bearer ${accessToken}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  // Handle 401 Unauthorized - try to refresh token
  if (response.status === 401 && !isRetry) {
    const refreshToken = getRefreshToken();

    // Only try to refresh if we have a refresh token and this isn't already a retry
    if (refreshToken && !endpoint.includes("/v1/auth/refresh")) {
      try {
        // Attempt to refresh the access token
        await authApi.refreshToken(refreshToken);

        // Retry the original request with new token
        return request<T>(endpoint, options, true);
      } catch {
        // Refresh failed, clear tokens and throw original error
        clearTokens();
        const errorData: APIError = await response.json().catch(() => ({
          detail: "Session expired. Please login again.",
          timestamp: new Date().toISOString(),
        }));
        throw new ApiError(response.status, errorData);
      }
    }
  }

  // Handle other error responses
  if (!response.ok) {
    const errorData: APIError = await response.json().catch(() => ({
      detail: "An unexpected error occurred",
      timestamp: new Date().toISOString(),
    }));

    throw new ApiError(response.status, errorData);
  }

  // Parse JSON response
  return response.json();
}

// ==================== Authentication API ====================

export const authApi = {
  /**
   * Login with email and password
   */
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    const response = await request<LoginResponse>("/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(credentials),
    });

    console.log("Login response:", response);

    // Store tokens
    setTokens(response.access_token, response.refresh_token);

    return response;
  },

  /**
   * Refresh access token
   */
  async refreshToken(refreshToken: string): Promise<RefreshTokenResponse> {
    const response = await request<RefreshTokenResponse>("/v1/auth/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken } as RefreshTokenRequest),
    });

    // Update access token while keeping existing refresh token
    setTokens(response.access_token, refreshToken);

    return response;
  },

  /**
   * Get current user info
   */
  async getCurrentUser(): Promise<User> {
    return request<User>("/v1/auth/me", {
      method: "GET",
    });
  },

  /**
   * Request password reset
   */
  async forgotPassword(email: string): Promise<MessageResponse> {
    return request<MessageResponse>("/v1/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email } as ForgotPasswordRequest),
    });
  },

  /**
   * Reset password with token
   */
  async resetPassword(data: ResetPasswordRequest): Promise<MessageResponse> {
    return request<MessageResponse>("/v1/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  /**
   * Change password for authenticated user
   */
  async changePassword(data: ChangePasswordRequest): Promise<MessageResponse> {
    return request<MessageResponse>("/v1/auth/change-password", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  /**
   * Logout current user
   */
  async logout(): Promise<MessageResponse> {
    const response = await request<MessageResponse>("/v1/auth/logout", {
      method: "POST",
    });

    // Clear tokens
    clearTokens();

    return response;
  },
};

// ==================== User Management API ====================

export const userApi = {
  /**
   * List all users with filtering and pagination
   */
  async listUsers(params: {
    page?: number;
    page_size?: number;
    status?: string;
    role?: string;
    search?: string;
  } = {}): Promise<UserListResponse> {
    const queryParams = new URLSearchParams();

    if (params.page) queryParams.append("page", params.page.toString());
    if (params.page_size) queryParams.append("page_size", params.page_size.toString());
    if (params.status) queryParams.append("status", params.status);
    if (params.role) queryParams.append("role", params.role);
    if (params.search) queryParams.append("search", params.search);

    const query = queryParams.toString();
    const endpoint = query ? `/v1/users?${query}` : "/v1/users";

    return request<UserListResponse>(endpoint, {
      method: "GET",
    });
  },

  /**
   * Get user by ID
   */
  async getUser(userId: number): Promise<User> {
    return request<User>(`/v1/users/${userId}`, {
      method: "GET",
    });
  },

  /**
   * Create new user
   */
  async createUser(userData: UserCreate): Promise<User> {
    return request<User>("/v1/users", {
      method: "POST",
      body: JSON.stringify(userData),
    });
  },

  /**
   * Invite new user
   */
  async inviteUser(inviteData: UserInvite): Promise<MessageResponse> {
    return request<MessageResponse>("/v1/users/invite", {
      method: "POST",
      body: JSON.stringify(inviteData),
    });
  },

  /**
   * Update user
   */
  async updateUser(userId: number, userData: UserUpdate): Promise<User> {
    return request<User>(`/v1/users/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(userData),
    });
  },

  /**
   * Deactivate user
   */
  async deactivateUser(userId: number): Promise<MessageResponse> {
    return request<MessageResponse>(`/v1/users/${userId}/deactivate`, {
      method: "POST",
    });
  },

  /**
   * Reactivate user
   */
  async reactivateUser(userId: number): Promise<MessageResponse> {
    return request<MessageResponse>(`/v1/users/${userId}/reactivate`, {
      method: "POST",
    });
  },

  /**
   * Delete user
   */
  async deleteUser(userId: number): Promise<MessageResponse> {
    return request<MessageResponse>(`/v1/users/${userId}`, {
      method: "DELETE",
    });
  },

  /**
   * Get user activity logs
   */
  async getUserActivity(
    userId: number,
    params: { page?: number; page_size?: number } = {}
  ): Promise<AuditLogListResponse> {
    const queryParams = new URLSearchParams();

    if (params.page) queryParams.append("page", params.page.toString());
    if (params.page_size) queryParams.append("page_size", params.page_size.toString());

    const query = queryParams.toString();
    const endpoint = query
      ? `/v1/users/${userId}/activity?${query}`
      : `/v1/users/${userId}/activity`;

    return request<AuditLogListResponse>(endpoint, {
      method: "GET",
    });
  },
};

// ==================== Dashboard API ====================

export const dashboardApi = {
  /**
   * Get dashboard overview
   */
  async getDashboard(): Promise<DashboardResponse> {
    return request<DashboardResponse>("/v1/dashboard", {
      method: "GET",
    });
  },

  /**
   * Get services status
   */
  async getServicesStatus(): Promise<ServiceHealth[]> {
    return request<ServiceHealth[]>("/v1/dashboard/services", {
      method: "GET",
    });
  },

  /**
   * Get user metrics
   */
  async getUserMetrics(): Promise<unknown> {
    return request<unknown>("/v1/dashboard/metrics/users", {
      method: "GET",
    });
  },

  /**
   * Get query metrics
   */
  async getQueryMetrics(): Promise<unknown> {
    return request<unknown>("/v1/dashboard/metrics/queries", {
      method: "GET",
    });
  },

  /**
   * Get test metrics
   */
  async getTestMetrics(): Promise<unknown> {
    return request<unknown>("/v1/dashboard/metrics/tests", {
      method: "GET",
    });
  },
};
