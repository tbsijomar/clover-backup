/**
 * Authentication context for Project Clover Admin Console
 * Manages user authentication state and provides auth methods
 */

import React, { createContext, useContext, useState, useEffect } from "react";
import type { ReactNode } from "react";
import { authApi, getRefreshToken, clearTokens, ApiError, getStoredUser, setStoredUser } from "./api";
import type { User, AuthContextType } from "./types";

// Create auth context
const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
  children: ReactNode;
}

/**
 * Auth provider component
 */
export function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUserState] = useState<User | null>(() => getStoredUser());
  const [isLoading, setIsLoading] = useState(true);

  const updateUser = (next: User | null) => {
    setUserState(next);
    setStoredUser(next);
  };

  /**
   * Load user on mount - with automatic token refresh
   */
  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    const handleTokensCleared = () => {
      setUserState(null);
    };

    window.addEventListener("auth:tokens-cleared", handleTokensCleared);

    return () => {
      window.removeEventListener("auth:tokens-cleared", handleTokensCleared);
    };
  }, []);

  useEffect(() => {
    const loadUser = async () => {
      // Check if we have tokens
      const refreshToken = getRefreshToken();

      if (!refreshToken) {
        // No tokens, user needs to login
        updateUser(null);
        setIsLoading(false);
        return;
      }

      try {
        // Try to get current user (will auto-refresh if access token expired)
        const currentUser = await authApi.getCurrentUser();
        updateUser(currentUser);
      } catch (error) {
        console.error("Failed to load user:", error);

        if (error instanceof ApiError && (error.status === 401 || error.status === 403)) {
          clearTokens();
          updateUser(null);
        }
      } finally {
        setIsLoading(false);
      }
    };

    loadUser();
  }, []);

  /**
   * Login user
   */
  const login = async (email: string, password: string, rememberMe: boolean) => {
    setIsLoading(true);
    try {
      const response = await authApi.login({ email, password, remember_me: rememberMe });
      
      console.log("Login successful, user:", response.user);
      
      updateUser(response.user);
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Logout user
   */
  const logout = async () => {
    setIsLoading(true);
    try {
      await authApi.logout();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      updateUser(null);
      clearTokens();
      setIsLoading(false);
    }
  };

  /**
   * Refresh access token
   */
  const refreshToken = async () => {
    const refresh = getRefreshToken();
    if (!refresh) {
      throw new Error("No refresh token available");
    }

    await authApi.refreshToken(refresh);

    // Reload user data
    const currentUser = await authApi.getCurrentUser();
    updateUser(currentUser);
  };

  const value: AuthContextType = {
    user,
    isAuthenticated: !!user && !!getRefreshToken(),
    isLoading,
    login,
    logout,
    refreshToken,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Hook to use auth context
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
