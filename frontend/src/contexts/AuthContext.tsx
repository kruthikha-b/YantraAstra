import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';
import type { User } from '../types';

interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('yantraastra_token'));
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('yantraastra_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    const handleAuthExpired = () => {
      setToken(null);
      setUser(null);
    };

    window.addEventListener('yantraastra-auth-expired', handleAuthExpired);
    return () => window.removeEventListener('yantraastra-auth-expired', handleAuthExpired);
  }, []);

  useEffect(() => {
    async function verifyUser() {
      const storedToken = localStorage.getItem('yantraastra_token');
      if (storedToken) {
        try {
          const res = await api.auth.me();
          setUser(res.user);
          localStorage.setItem('yantraastra_user', JSON.stringify(res.user));
        } catch (err) {
          localStorage.removeItem('yantraastra_token');
          localStorage.removeItem('yantraastra_user');
          setToken(null);
          setUser(null);
        }
      }
      setIsLoading(false);
    }
    verifyUser();
  }, []);

  const login = (newToken: string, newUser: User) => {
    localStorage.setItem('yantraastra_token', newToken);
    localStorage.setItem('yantraastra_user', JSON.stringify(newUser));
    setToken(newToken);
    setUser(newUser);
  };

  const logout = () => {
    localStorage.removeItem('yantraastra_token');
    localStorage.removeItem('yantraastra_user');
    setToken(null);
    setUser(null);
  };

  const refreshUser = async () => {
    try {
      const res = await api.auth.me();
      setUser(res.user);
      localStorage.setItem('yantraastra_user', JSON.stringify(res.user));
    } catch (e) {
      // quiet fail
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        isLoading,
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
