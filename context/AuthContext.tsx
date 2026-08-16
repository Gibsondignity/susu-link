import React, { createContext, useContext, useState, ReactNode } from 'react';
import { User } from '../types';
import { mockUsers, currentUser } from '../data/mockData';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (phone: string, password: string) => Promise<boolean>;
  register: (data: { firstName: string; lastName: string; phone: string; email: string; password: string }) => Promise<boolean>;
  verifyOtp: (code: string) => Promise<boolean>;
  verifyIdentity: (data: { fullName: string; dob: string; ghanaCardPin: string; region: string; digitalAddress: string }) => Promise<boolean>;
  logout: () => void;
  updateUser: (updates: Partial<User>) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(currentUser);
  const [isLoading, setIsLoading] = useState(false);

  const login = async (phone: string, password: string): Promise<boolean> => {
    setIsLoading(true);
    await new Promise((resolve) => setTimeout(resolve, 1200));
    const found = mockUsers.find((u) => u.phone.includes(phone.replace(/\D/g, '').slice(-9)));
    if (found) {
      setUser(found);
      setIsLoading(false);
      return true;
    }
    if (phone.length >= 9 && password.length >= 4) {
      setUser(currentUser);
      setIsLoading(false);
      return true;
    }
    setIsLoading(false);
    return false;
  };

  const register = async (data: { firstName: string; lastName: string; phone: string; email: string; password: string }): Promise<boolean> => {
    setIsLoading(true);
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const newUser: User = {
      id: `user-${Date.now()}`,
      firstName: data.firstName,
      lastName: data.lastName,
      phone: data.phone,
      email: data.email,
      avatar: `https://ui-avatars.com/api/?name=${encodeURIComponent(data.firstName + '+' + data.lastName)}&background=0A3D2E&color=fff&size=128`,
      isVerified: false,
      verification: { identity: false, phone: false, payoutAccount: false },
      payoutAccount: undefined,
      susuActivity: { completedCycles: 0, activeRooms: 0, contributions: 0, onTimePercentage: 0 },
      security: { biometricEnabled: false, appPinEnabled: false },
    };
    setUser(newUser);
    setIsLoading(false);
    return true;
  };

  const verifyOtp = async (code: string): Promise<boolean> => {
    setIsLoading(true);
    await new Promise((resolve) => setTimeout(resolve, 1000));
    if (code.length === 6) {
      if (user) {
        setUser({ ...user, verification: { ...user.verification, phone: true } });
      }
      setIsLoading(false);
      return true;
    }
    setIsLoading(false);
    return false;
  };

  const verifyIdentity = async (data: { fullName: string; dob: string; ghanaCardPin: string; region: string; digitalAddress: string }): Promise<boolean> => {
    setIsLoading(true);
    await new Promise((resolve) => setTimeout(resolve, 2000));
    if (user) {
      setUser({
        ...user,
        isVerified: true,
        verification: { ...user.verification, identity: true },
      });
    }
    setIsLoading(false);
    return true;
  };

  const logout = () => {
    setUser(null);
  };

  const updateUser = (updates: Partial<User>) => {
    if (user) {
      setUser({ ...user, ...updates });
    }
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, isLoading, login, register, verifyOtp, verifyIdentity, logout, updateUser }}>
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
