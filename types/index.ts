export interface User {
  id: string;
  firstName: string;
  lastName: string;
  phone: string;
  email: string;
  avatar?: string;
  isVerified: boolean;
  verification: {
    identity: boolean;
    phone: boolean;
    payoutAccount: boolean;
  };
  payoutAccount?: {
    provider: string;
    name: string;
    number: string;
  };
  susuActivity: {
    completedCycles: number;
    activeRooms: number;
    contributions: number;
    onTimePercentage: number;
  };
  security: {
    biometricEnabled: boolean;
    appPinEnabled: boolean;
  };
}

export interface Member {
  id: string;
  userId: string;
  name: string;
  avatar?: string;
  isVerified: boolean;
  role: 'admin' | 'member';
  hasReceived: boolean;
  hasPaid: boolean;
  isEligible: boolean;
  joinRequestStatus?: 'pending' | 'approved' | 'rejected';
}

export interface Room {
  id: string;
  name: string;
  description: string;
  code: string;
  adminId: string;
  adminName: string;
  contributionAmount: number;
  frequency: 'daily' | 'weekly';
  contributionDay?: string;
  maxMembers: number;
  currentRound: number;
  totalRounds: number;
  currentPot: number;
  status: 'forming' | 'active' | 'completed' | 'dissolved';
  createdAt: string;
  cycleStartDate?: string;
  members: Member[];
  joinRequests: JoinRequest[];
  votingDeadline?: string;
  votesCast: number;
  userVote?: string;
}

export interface JoinRequest {
  id: string;
  userId: string;
  name: string;
  phone: string;
  verified: boolean;
  susuHistory: string;
  status: 'pending' | 'approved' | 'rejected';
  requestedAt: string;
}

export interface Contribution {
  id: string;
  roomId: string;
  roomName: string;
  memberId: string;
  memberName: string;
  amount: number;
  platformFee: number;
  total: number;
  round: number;
  status: 'pending' | 'paid' | 'late';
  paidAt?: string;
  dueDate: string;
  transactionRef?: string;
  paymentMethod?: string;
}

export interface Vote {
  id: string;
  roomId: string;
  round: number;
  voterId: string;
  voterName: string;
  candidateId: string;
  candidateName: string;
  votedAt: string;
}

export interface VoteResult {
  roomId: string;
  round: number;
  winnerId: string;
  winnerName: string;
  votesReceived: number;
  totalVotes: number;
  payoutAmount: number;
  status: 'processing' | 'paid';
  results: { candidateId: string; candidateName: string; votes: number }[];
  votes: Vote[];
}

export interface Cycle {
  id: string;
  roomId: string;
  roomName: string;
  cycleNumber: number;
  totalRounds: number;
  rounds: {
    roundNumber: number;
    recipientId?: string;
    recipientName?: string;
    status: 'pending' | 'active' | 'completed';
    payoutAmount?: number;
    payoutStatus?: 'pending' | 'processing' | 'paid';
    completedAt?: string;
  }[];
  startedAt: string;
  completedAt?: string;
}

export interface Transaction {
  id: string;
  type: 'contribution' | 'payout' | 'vote' | 'room_activity';
  roomId?: string;
  roomName: string;
  description: string;
  amount: number;
  currency: string;
  status: 'success' | 'pending' | 'failed';
  date: string;
  transactionRef?: string;
  paymentMethod?: string;
}

export interface Notification {
  id: string;
  title: string;
  message: string;
  type: 'contribution' | 'voting' | 'payout' | 'room' | 'system' | 'verification';
  read: boolean;
  date: string;
  actionRoute?: string;
}

export interface Dispute {
  id: string;
  roomId?: string;
  roomName?: string;
  category: string;
  description: string;
  status: 'open' | 'in_progress' | 'resolved';
  createdAt: string;
}
