import React, { createContext, useContext, useState, ReactNode } from 'react';
import { Room, Member, Contribution, Vote, VoteResult, JoinRequest, Cycle } from '../types';
import { mockRooms, mockVoteResult, mockCycle } from '../data/mockData';
import { PLATFORM_FEE_PERCENTAGE } from '../constants';
import { useAuth } from './AuthContext';
import { generateRoomCode, generateTransactionRef } from '../utils/helpers';

interface RoomContextType {
  rooms: Room[];
  selectedRoom: Room | null;
  setSelectedRoom: (room: Room | null) => void;
  createRoom: (data: { name: string; description: string; amount: number; frequency: 'daily' | 'weekly'; day?: string; maxMembers: number }) => Room;
  joinRoom: (roomId: string) => Promise<boolean>;
  leaveRoom: (roomId: string) => void;
  makeContribution: (roomId: string, method: string) => Promise<{ success: boolean; transactionRef: string }>;
  submitVote: (roomId: string, candidateId: string) => Promise<boolean>;
  startVoting: (roomId: string) => void;
  closeVoting: (roomId: string) => VoteResult | null;
  startNewCycle: (roomId: string) => void;
  dissolveRoom: (roomId: string) => void;
  approveJoinRequest: (roomId: string, requestId: string) => void;
  rejectJoinRequest: (roomId: string, requestId: string) => void;
  getVoteResult: (roomId: string) => VoteResult | null;
  getCycle: (roomId: string) => Cycle | null;
  platformFee: number;
}

const RoomContext = createContext<RoomContextType | undefined>(undefined);

export const RoomProvider = ({ children }: { children: ReactNode }) => {
  const [rooms, setRooms] = useState<Room[]>(mockRooms);
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null);
  const { user } = useAuth();

  const createRoom = (data: { name: string; description: string; amount: number; frequency: 'daily' | 'weekly'; day?: string; maxMembers: number }): Room => {
    const newRoom: Room = {
      id: `room-${Date.now()}`,
      name: data.name,
      description: data.description,
      code: generateRoomCode(),
      adminId: user?.id || 'user-1',
      adminName: user ? `${user.firstName} ${user.lastName}` : 'Kwame Asante',
      contributionAmount: data.amount,
      frequency: data.frequency,
      contributionDay: data.day,
      maxMembers: data.maxMembers,
      currentRound: 0,
      totalRounds: 0,
      currentPot: 0,
      status: 'forming',
      createdAt: new Date().toISOString(),
      members: user ? [{
        id: `member-${Date.now()}`,
        userId: user.id,
        name: `${user.firstName} ${user.lastName}`,
        avatar: user.avatar,
        isVerified: user.isVerified,
        role: 'admin',
        hasReceived: false,
        hasPaid: false,
        isEligible: false,
      }] : [],
      joinRequests: [],
      votesCast: 0,
      userVote: undefined,
    };
    setRooms([...rooms, newRoom]);
    setSelectedRoom(newRoom);
    return newRoom;
  };

  const joinRoom = async (roomId: string): Promise<boolean> => {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId && room.status === 'forming' && room.members.length < room.maxMembers) {
          if (user && !room.members.find((m) => m.userId === user.id)) {
            const newMember: Member = {
              id: `member-${Date.now()}`,
              userId: user.id,
              name: `${user.firstName} ${user.lastName}`,
              avatar: user.avatar,
              isVerified: user.isVerified,
              role: 'member',
              hasReceived: false,
              hasPaid: false,
              isEligible: false,
              joinRequestStatus: 'pending',
            };
            return {
              ...room,
              members: [...room.members, newMember],
              joinRequests: room.joinRequests.map((req) =>
                req.userId === user.id ? { ...req, status: 'pending' as const } : req
              ),
            };
          }
        }
        return room;
      })
    );
    return true;
  };

  const leaveRoom = (roomId: string) => {
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId && user) {
          return {
            ...room,
            members: room.members.filter((m) => m.userId !== user.id),
          };
        }
        return room;
      })
    );
    if (selectedRoom?.id === roomId) {
      setSelectedRoom(null);
    }
  };

  const makeContribution = async (roomId: string, method: string): Promise<{ success: boolean; transactionRef: string }> => {
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const txnRef = generateTransactionRef();
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId && user) {
          const updatedMembers = room.members.map((m) =>
            m.userId === user.id ? { ...m, hasPaid: true, isEligible: true } : m
          );
          const fee = (room.contributionAmount * PLATFORM_FEE_PERCENTAGE) / 100;
          return {
            ...room,
            currentPot: room.currentPot + room.contributionAmount,
            members: updatedMembers,
          };
        }
        return room;
      })
    );
    setSelectedRoom((prev) => {
      if (prev && prev.id === roomId && user) {
        return {
          ...prev,
          currentPot: prev.currentPot + prev.contributionAmount,
          members: prev.members.map((m) =>
            m.userId === user.id ? { ...m, hasPaid: true, isEligible: true } : m
          ),
        };
      }
      return prev;
    });
    return { success: true, transactionRef: txnRef };
  };

  const submitVote = async (roomId: string, candidateId: string): Promise<boolean> => {
    await new Promise((resolve) => setTimeout(resolve, 800));
    if (!user) return false;
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId) {
          const candidate = room.members.find((m) => m.id === candidateId);
          if (!candidate || room.userVote) return room;
          return {
            ...room,
            votesCast: room.votesCast + 1,
            userVote: candidateId,
          };
        }
        return room;
      })
    );
    setSelectedRoom((prev) => {
      if (prev && prev.id === roomId) {
        return { ...prev, votesCast: prev.votesCast + 1, userVote: candidateId };
      }
      return prev;
    });
    return true;
  };

  const startVoting = (roomId: string) => {
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId && room.status === 'active') {
          return { ...room, currentRound: room.currentRound + 1, status: 'active' };
        }
        return room;
      })
    );
    setSelectedRoom((prev) => {
      if (prev && prev.id === roomId && prev.status === 'active') {
        return { ...prev, currentRound: prev.currentRound + 1 };
      }
      return prev;
    });
  };

  const closeVoting = (roomId: string): VoteResult | null => {
    const room = rooms.find((r) => r.id === roomId);
    if (!room) return null;
    const eligible = room.members.filter((m) => m.isEligible && !m.hasReceived);
    if (eligible.length === 0) return null;
    const winner = eligible[Math.floor(Math.random() * eligible.length)];
    const results = eligible.map((m) => ({
      candidateId: m.id,
      candidateName: m.name,
      votes: m.id === winner.id ? Math.floor(Math.random() * 3) + 3 : Math.floor(Math.random() * 2),
    }));
    const totalVotes = results.reduce((sum, r) => sum + r.votes, 0);
    const winnerResult = results.find((r) => r.candidateId === winner.id)!;
    winnerResult.votes = totalVotes - results.filter((r) => r.candidateId !== winner.id).reduce((sum, r) => sum + r.votes, 0) + Math.floor(Math.random() * 2) + 1;
    const finalTotal = results.reduce((sum, r) => sum + r.votes, 0);
    return {
      roomId: room.id,
      round: room.currentRound,
      winnerId: winner.userId,
      winnerName: winner.name,
      votesReceived: winnerResult.votes,
      totalVotes: finalTotal,
      payoutAmount: room.currentPot,
      status: 'processing',
      results,
      votes: [],
    };
  };

  const getVoteResult = (roomId: string): VoteResult | null => {
    return mockVoteResult;
  };

  const startNewCycle = (roomId: string) => {
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId) {
          return {
            ...room,
            currentRound: 0,
            currentPot: 0,
            status: 'active',
            votingDeadline: undefined,
            votesCast: 0,
            userVote: undefined,
            members: room.members.map((m) => ({
              ...m,
              hasReceived: false,
              hasPaid: false,
              isEligible: false,
            })),
          };
        }
        return room;
      })
    );
    setSelectedRoom((prev) => {
      if (prev && prev.id === roomId) {
        return {
          ...prev,
          currentRound: 0,
          currentPot: 0,
          status: 'active',
          votingDeadline: undefined,
          votesCast: 0,
          userVote: undefined,
          members: prev.members.map((m) => ({
            ...m,
            hasReceived: false,
            hasPaid: false,
            isEligible: false,
          })),
        };
      }
      return prev;
    });
  };

  const dissolveRoom = (roomId: string) => {
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId) {
          return { ...room, status: 'dissolved' };
        }
        return room;
      })
    );
    if (selectedRoom?.id === roomId) {
      setSelectedRoom(null);
    }
  };

  const approveJoinRequest = (roomId: string, requestId: string) => {
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId) {
          const request = room.joinRequests.find((r) => r.id === requestId);
          if (request && room.members.length < room.maxMembers) {
            const newMember: Member = {
              id: `member-${Date.now()}`,
              userId: request.userId,
              name: request.name,
              isVerified: request.verified,
              role: 'member',
              hasReceived: false,
              hasPaid: false,
              isEligible: false,
            };
            return {
              ...room,
              members: [...room.members, newMember],
              joinRequests: room.joinRequests.map((r) =>
                r.id === requestId ? { ...r, status: 'approved' as const } : r
              ),
            };
          }
        }
        return room;
      })
    );
  };

  const rejectJoinRequest = (roomId: string, requestId: string) => {
    setRooms((prev) =>
      prev.map((room) => {
        if (room.id === roomId) {
          return {
            ...room,
            joinRequests: room.joinRequests.map((r) =>
              r.id === requestId ? { ...r, status: 'rejected' as const } : r
            ),
          };
        }
        return room;
      })
    );
  };

  const getCycle = (roomId: string): Cycle | null => {
    return mockCycle;
  };

  return (
    <RoomContext.Provider
      value={{
        rooms,
        selectedRoom,
        setSelectedRoom,
        createRoom,
        joinRoom,
        leaveRoom,
        makeContribution,
        submitVote,
        startVoting,
        closeVoting,
        startNewCycle,
        dissolveRoom,
        approveJoinRequest,
        rejectJoinRequest,
        getVoteResult,
        getCycle,
        platformFee: PLATFORM_FEE_PERCENTAGE,
      }}
    >
      {children}
    </RoomContext.Provider>
  );
};

export const useRooms = (): RoomContextType => {
  const context = useContext(RoomContext);
  if (!context) {
    throw new Error('useRooms must be used within a RoomProvider');
  }
  return context;
};
