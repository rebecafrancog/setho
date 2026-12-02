/** Modelos principais do domínio SETHO. */
export type AccountRole = 'user' | 'ong';

export interface Account {
  id: string;
  name: string;
  email: string;
  password: string;
  city: string;
  state?: string;  
  cep?: string;    
  phone?: string;  
  role: AccountRole;
  org?: string;
  photo?: string;
  remember?: boolean;
  notifications?: boolean;
  /** Selo "Apoiador SETHO": a conta apoiou a manutenção da plataforma. */
  supporter?: boolean;
  /** CPF da conta de voluntário, mascarado ("***.***.247-25"). */
  cpfMascarado?: string;
  /** Equipe SETHO: vê a "Área da equipe" (aprovar pedidos de selo). */
  isAdmin?: boolean;
  /** false = conta criada pelo "Entrar com Google", ainda sem senha no SETHO. */
  hasPassword?: boolean;
  /** A conta tem uma conta Google ligada. */
  google?: boolean;
}

export interface Organization {
  id: string;
  /** Conta dona da ONG. */
  user_id?: string;
  name: string;
  city: string;
  district: string;
  category: string;
  description: string;
  mission: string;
  history: string;
  mainNeeds?: string;  
  image: string;
  cover?: string;
  state?: string;
  cep?: string;
  address?: string;
  phone?: string;  
  cnpj?: string;
  /** Chave Pix da ONG, já padronizada pelo backend. */
  pixKey?: string | null;
  /** Selo "Apoiador SETHO": a conta dona da ONG apoiou a manutenção da plataforma. */
  supporter?: boolean;
}

export interface FundingItem {
  id: string;
  org: string;
  title: string;
  description: string;
  goal: number;
  raised: number;
  deadline: string;
  status: string;
  image?: string;
  category?: string;
  objective?: string;
  audience?: string;
}

export interface Opportunity {
  id: string;
  org: string;
  title: string;
  description: string;
  category: string;
  /** Data de início (AAAA-MM-DD). */
  date: string;
  /** Data de término estimada (RN03). */
  endDate?: string;
  time: string;
  location: string;
  slots: number;
  requirements: string;
  status: string;
  image?: string;
  /** Vagas ainda livres (calculadas pelo backend). */
  available_slots?: number;
}

/** Situação da doação. */
export type DonationStatus = 'pendente' | 'confirmada' | 'nao_recebida';

export const donationStatusLabel: Record<DonationStatus, string> = {
  pendente: 'Aguardando a ONG',
  confirmada: 'Confirmada',
  nao_recebida: 'Não recebida',
};

export interface Donation {
  id: string;
  org: string;
  user: string;
  amount: number;
  date: string;
  target?: string;
  targetTitle?: string;
  status: DonationStatus;
  /** Nome de quem doou: só vem na lista da ONG que recebeu. */
  donorName?: string;
}

/** Só doações confirmadas entram nos totais (arrecadado, total doado...). */
export const isConfirmed = (d: Donation) => d.status === 'confirmada';

export interface Registration {
  id: string;
  user: string;
  name: string;
  /** WhatsApp do voluntário: só aparece para a ONG da vaga. */
  phone?: string | null;
  supporter?: boolean;
  opportunity: string;
  org: string;
  date: string;
  status: string;
}

/** Doação escolhida na tela "Doar", ainda esperando o Pix (sem data). */
export type PendingDonation = Omit<Donation, 'date' | 'status'>;

export interface Notification {
  id: string;
  text: string;
  owner: string;
  read: boolean;
  date: string;
}

export interface SethoDatabase {
  orgs: Organization[];
  needs: FundingItem[];
  projects: FundingItem[];
  opportunities: Opportunity[];
  donations: Donation[];
  registrations: Registration[];
  accounts: Account[];
  session: Account | null;
  notifications: Notification[];
  favorites: string[];
}
