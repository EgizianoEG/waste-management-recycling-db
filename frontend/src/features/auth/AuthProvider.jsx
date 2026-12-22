import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { apiRequest, getToken, setToken } from '../../api/client.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [bootstrapError, setBootstrapError] = useState(null);
  const queryClient = useQueryClient();

  async function restoreSession() {
    setBootstrapError(null);
    if (!getToken()) {
      setUser(null);
      setReady(true);
      return;
    }
    try {
      const profile = await apiRequest('/auth/me');
      setUser(profile);
    } catch (error) {
      if (error.status === 401) {
        setToken(null);
        setUser(null);
      } else {
        setBootstrapError(error);
      }
    } finally {
      setReady(true);
    }
  }

  useEffect(() => {
    restoreSession();
    const handleExpired = () => {
      setToken(null);
      setUser(null);
      queryClient.clear();
    };
    window.addEventListener('wm:session-expired', handleExpired);
    return () => window.removeEventListener('wm:session-expired', handleExpired);
  }, [queryClient]);

  async function signIn(credentials) {
    const result = await apiRequest('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
    setToken(result.access_token);
    queryClient.clear();
    setUser(result.user);
    return result.user;
  }

  async function registerCitizen(values) {
    const result = await apiRequest('/auth/register', {
      method: 'POST',
      body: JSON.stringify(values),
    });
    setToken(result.access_token);
    queryClient.clear();
    setUser(result.user);
    return result.user;
  }

  function signOut() {
    setToken(null);
    setUser(null);
    setBootstrapError(null);
    queryClient.clear();
  }

  const value = useMemo(() => ({
    user,
    ready,
    bootstrapError,
    restoreSession,
    signIn,
    signOut,
    registerCitizen,
  }), [user, ready, bootstrapError]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error('useAuth must be used inside AuthProvider.');
  }
  return value;
}
