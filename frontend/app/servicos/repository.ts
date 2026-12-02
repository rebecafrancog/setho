import type {
  Account,
  AccountRole,
  Donation,
  DonationStatus,
  FundingItem,
  Notification,
  Opportunity,
  Organization,
  Registration,
  SethoDatabase,
} from "../modelos/setho";
import { api, clearToken, getToken, replaceToken, setToken, sid } from "./api";

type ApiId = string | number;

type ApiUser = {
  id: ApiId;
  name: string;
  email: string;
  city: string;
  state?: string | null;
  cep?: string | null;
  phone?: string | null;
  role: AccountRole;
  org?: ApiId | null;
  photo?: string | null;
  notifications?: boolean;
  supporter?: boolean;
  cpfMascarado?: string | null;
  isAdmin?: boolean;
  hasPassword?: boolean;
  google?: boolean;
};

type ApiOrg = Omit<Organization, "id" | "user_id"> & {
  id: ApiId;
  user_id?: ApiId;
};

/** Necessidade, projeto ou oportunidade: o dono vem em "org" ou "org_id". */
type ApiItem<T> = Omit<T, "id" | "org"> & {
  id: ApiId;
  org?: ApiId;
  org_id?: ApiId;
};

type ApiDonation = Omit<Donation, "id" | "org" | "user" | "target"> & {
  id: ApiId;
  org: ApiId;
  user: ApiId;
  target?: ApiId | null;
};

type ApiRegistration = Omit<
  Registration,
  "id" | "user" | "opportunity" | "org"
> & {
  id: ApiId;
  user: ApiId;
  opportunity: ApiId;
  org: ApiId | null;
};

type ApiNotification = {
  id: ApiId;
  text: string;
  read: boolean;
  date: string;
  user_id?: ApiId | null;
  org_id?: ApiId | null;
};

type AuthPayload = { access_token: string; user: ApiUser };

/** Primeiro acesso pelo Google: a conta ainda não existe no SETHO. */
export type GoogleSignup = { credential: string; name: string; email: string };

type GooglePayload =
  | AuthPayload
  | { needs_registration: true; name: string; email: string };

/** Por onde chega o código de recuperação de senha. */
export type RecoveryChannel = "email" | "sms" | "whatsapp";

/** Pedido do selo "Apoiador SETHO" (o e-mail é o usado no Apoia.se). */
export type SupporterRequestInfo = {
  id: number;
  apoiaEmail: string;
  status: "pendente" | "aprovado" | "recusado";
  date: string;
  /** Só na área da equipe: de quem é o pedido. */
  account?: AdminAccount;
};

/** Conta como a equipe SETHO vê na busca (nome da ONG, se for ONG). */
export type AdminAccount = {
  id: number;
  name: string;
  email: string;
  role: AccountRole;
  supporter: boolean;
};

/** Dados que o formulário de cadastro da ONG envia (as 4 etapas juntas). */
export type OngSignup = {
  name: string;
  cnpj: string;
  category: string;
  phone: string;
  cep: string;
  state: string;
  city: string;
  district: string;
  address: string;
  history: string;
  description: string;
  mission: string;
  mainNeeds: string;
  image?: string;
  /** Opcional: sem chave, a ONG fica com o Pix de demonstração. */
  pixKey?: string;
  responsible: string;
  email: string;
  password: string;
};

/** Campos do perfil público da ONG enviados em POST /api/ong/profile. */
export type OngProfileInput = Omit<OngSignup, "responsible" | "email" | "password">;

export type AiTask = "divulgar" | "revisar" | "melhorar";
export type AiChannel = "instagram" | "whatsapp" | "site";
export type AiTone = "acolhedor" | "animado" | "formal";
/** Formato fixo devolvido pelo backend (structured output do LLM). */
export type AiResult = {
  texto: string;
  alteracoes: { antes: string; depois: string; motivo: string }[];
  dicas: string[];
  modelo: string;
  uso: { entrada: number; saida: number };
};

function mapUser(user: ApiUser, remember = true): Account {
  return {
    id: sid(user.id),
    name: user.name,
    email: user.email,
    password: "",
    city: user.city,
    state: user.state || "",
    cep: user.cep || "",
    phone: user.phone || "",
    role: user.role,
    org: user.org != null ? sid(user.org) : undefined,
    photo: user.photo ?? undefined,
    remember,
    notifications: user.notifications !== false,
    supporter: user.supporter === true,
    cpfMascarado: user.cpfMascarado ?? undefined,
    isAdmin: user.isAdmin === true,
    hasPassword: user.hasPassword !== false,
    google: user.google === true,
  };
}

function mapOrg(org: ApiOrg): Organization {
  return { ...org, id: sid(org.id), user_id: sid(org.user_id) };
}

function mapItem<T extends FundingItem | Opportunity>(item: ApiItem<T>): T {
  return {
    ...item,
    id: sid(item.id),
    org: sid(item.org ?? item.org_id),
  } as unknown as T;
}

function mapDonation(item: ApiDonation): Donation {
  return {
    ...item,
    id: sid(item.id),
    org: sid(item.org),
    user: sid(item.user),
    target: item.target != null ? sid(item.target) : undefined,
  };
}

function mapRegistration(item: ApiRegistration): Registration {
  return {
    ...item,
    id: sid(item.id),
    user: sid(item.user),
    opportunity: sid(item.opportunity),
    org: sid(item.org),
  };
}

function mapNotice(item: ApiNotification): Notification {
  return {
    id: sid(item.id),
    text: item.text,
    read: Boolean(item.read),
    date: item.date,
    owner: sid(item.user_id ?? item.org_id),
  };
}

const empty: SethoDatabase = {
  orgs: [],
  needs: [],
  projects: [],
  opportunities: [],
  donations: [],
  registrations: [],
  accounts: [],
  session: null,
  notifications: [],
  favorites: [],
};

/** O repositório agora lê o banco via API. */
export const repository = {
  async load(remember = true): Promise<SethoDatabase> {
    const mePromise = getToken() ? api<ApiUser>("/auth/me") : null;
    mePromise?.catch(() => undefined);
    try {
      const [orgs, needs, projects, opportunities] = await Promise.all([
        api<ApiOrg[]>("/api/orgs"),
        api<ApiItem<FundingItem>[]>("/api/needs"),
        api<ApiItem<FundingItem>[]>("/api/projects"),
        api<ApiItem<Opportunity>[]>("/api/opportunities"),
      ]);

      const data: SethoDatabase = {
        ...empty,
        orgs: orgs.map(mapOrg),
        needs: needs.map((n) => mapItem<FundingItem>(n)),
        projects: projects.map((p) => mapItem<FundingItem>(p)),
        opportunities: opportunities.map((o) => mapItem<Opportunity>(o)),
      };

      if (!mePromise) return data;

      try {
        const me = await mePromise;
        const session = mapUser(me, remember);

        if (me.role === "user") {
          const [notices, donations, registrations, favorites] =
            await Promise.all([
              api<ApiNotification[]>("/api/me/notifications"),
              api<ApiDonation[]>("/api/donations/me"),
              api<ApiRegistration[]>("/api/me/registrations"),
              api<ApiOrg[]>("/api/me/favorites"),
            ]);
          data.notifications = notices.map(mapNotice);
          data.donations = donations.map(mapDonation);
          data.registrations = registrations.map(mapRegistration);
          data.favorites = favorites.map((org) => sid(org.id));
        } else {
          const [notices, own, donations, registrations, minhasVagas] = await Promise.all([
            api<ApiNotification[]>("/api/me/notifications"),
            api<ApiOrg>("/api/ong/profile").catch(() => null),
            api<ApiDonation[]>("/api/ong/donations"),
            api<ApiRegistration[]>("/api/ong/registrations"),
            api<ApiItem<Opportunity>[]>("/api/ong/opportunities").catch(() => []),
          ]);
          data.notifications = notices.map(mapNotice);
          if (own) {
            const mapped = mapOrg(own);
            if (!data.orgs.some((org) => org.id === mapped.id))
              data.orgs.push(mapped);
            session.org = mapped.id;
            const minhas = minhasVagas.map((o) => mapItem<Opportunity>(o));
            data.opportunities = [
              ...data.opportunities.filter((o) => o.org !== mapped.id),
              ...minhas,
            ];
          }
          data.donations = donations.map(mapDonation);
          data.registrations = registrations.map(mapRegistration);
        }
        data.session = session;
        data.accounts = [session];
      } catch {
        clearToken();
        data.session = null;
      }

      return data;
    } catch {
      return structuredClone(empty);
    }
  },

  async login(email: string, password: string, remember = true) {
    const payload = await api<AuthPayload>(
      "/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      },
    );
    setToken(payload.access_token, remember);
    return mapUser(payload.user, remember);
  },

  /** Entrar com Google. */
  async loginGoogle(
    credential: string,
    remember = true,
  ): Promise<{ account: Account } | { signup: GoogleSignup }> {
    const payload = await api<GooglePayload>("/auth/google", {
      method: "POST",
      body: JSON.stringify({ credential }),
    });
    if ("needs_registration" in payload)
      return { signup: { credential, name: payload.name, email: payload.email } };
    setToken(payload.access_token, remember);
    return { account: mapUser(payload.user, remember) };
  },

  async registerUser(
    values: {
      name: string;
      /** Sem e-mail e senha quando o cadastro vem do Google. */
      email?: string;
      password?: string;
      city: string;
      state: string;
      cep: string;
      phone: string;
      /** CPF da pessoa voluntária (com ou sem máscara). */
      cpf: string;
      /** Credencial do "Entrar com Google" (no lugar de e-mail e senha). */
      googleCredential?: string;
      /** Confirmação do e-mail: código digitado e ticket recebido em pedirCodigoCadastro. */
      codigo?: string;
      ticket?: string;
    },
    remember = true,
  ) {
    const { googleCredential, ...dados } = values;
    const payload = await api<AuthPayload>(
      "/auth/register",
      {
        method: "POST",
        body: JSON.stringify({
          ...dados,
          role: "user",
          ...(googleCredential ? { google_credential: googleCredential } : {}),
        }),
      },
    );
    setToken(payload.access_token, remember);
    return mapUser(payload.user, remember);
  },

  /** googleCredential: cadastro vindo do "Entrar com Google" (sem e-mail e senha). */
  async registerOng(
    values: OngSignup,
    remember = true,
    googleCredential?: string,
    confirmacao?: { codigo: string; ticket: string },
  ) {
    const payload = await api<AuthPayload>(
      "/auth/register",
      {
        method: "POST",
        body: JSON.stringify({
          name: values.responsible,
          ...(googleCredential
            ? { google_credential: googleCredential }
            : { email: values.email, password: values.password, ...confirmacao }),
          cnpj: values.cnpj,
          city: values.city,
          state: values.state,
          cep: values.cep,
          phone: values.phone,
          role: "ong",
        }),
      },
    );
    setToken(payload.access_token, remember);
    await api("/api/ong/profile", {
      method: "POST",
      body: JSON.stringify({
        name: values.name,
        city: values.city,
        district: values.district,
        category: values.category,
        description: values.description,
        mission: values.mission,
        history: values.history,
        mainNeeds: values.mainNeeds,
        image: values.image || "/setho.jpeg",
        cnpj: values.cnpj,
        phone: values.phone,
        address: values.address,
        state: values.state,
        cep: values.cep,
        pixKey: values.pixKey,
      }),
    });
    return mapUser({ ...payload.user, role: "ong" }, remember);
  },

  async completeOngProfile(values: OngProfileInput) {
    return api("/api/ong/profile", {
      method: "POST",
      body: JSON.stringify({
        name: values.name,
        city: values.city,
        district: values.district,
        category: values.category,
        description: values.description,
        mission: values.mission,
        history: values.history,
        mainNeeds: values.mainNeeds,
        image: values.image || "/setho.jpeg",
        cnpj: values.cnpj,
        phone: values.phone,
        address: values.address,
        state: values.state,
        cep: values.cep,
        pixKey: values.pixKey,
      }),
    });
  },

  /** Etapa 1 do cadastro da ONG: o CNPJ é válido e ainda não está no SETHO? */
  /** Envia o código de confirmação para o e-mail de quem está se cadastrando. */
  pedirCodigoCadastro(email: string) {
    // dispensado: a confirmação está desligada no servidor; cria a conta direto.
    return api<{ ticket: string | null; mensagem: string; dispensado?: boolean }>("/auth/codigo-cadastro", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  checkCnpj(cnpj: string) {
    return api<{ cnpj: string; disponivel: boolean }>("/auth/cnpj-disponivel", {
      method: "POST",
      body: JSON.stringify({ cnpj }),
    });
  },


  /** O último pedido de selo desta conta (null se nunca pediu). */
  supporterRequest() {
    return api<SupporterRequestInfo | null>("/api/apoio/pedido");
  },

  /** "Já apoiei no Apoia.se com este e-mail": cria um pedido de selo. */
  requestSupporter(email: string) {
    return api<SupporterRequestInfo>("/api/apoio/pedido", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  /** Equipe: pedidos de selo esperando análise. */
  adminRequests() {
    return api<SupporterRequestInfo[]>("/api/admin/pedidos");
  },

  /** Equipe: aprova (dá o selo) ou recusa um pedido. */
  reviewSupporterRequest(id: number, status: "aprovado" | "recusado") {
    return api(`/api/admin/pedidos/${id}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
  },

  /** Equipe: busca contas por e-mail, nome da pessoa ou nome da ONG. */
  adminSearchAccounts(busca: string) {
    return api<AdminAccount[]>(
      "/api/admin/contas?busca=" + encodeURIComponent(busca.trim()),
    );
  },

  /** Equipe: dá ou tira o selo de uma conta. */
  adminSetSupporter(id: number, supporter: boolean) {
    return api(`/api/admin/contas/${id}/selo`, {
      method: "PUT",
      body: JSON.stringify({ supporter }),
    });
  },

  logout() {
    clearToken();
  },


  /** Usuário: registra uma doação (Pix simulado) em POST /api/donations. */
  donate(donation: {
    org: string;
    amount: number;
    target?: string;
    targetKind?: "need" | "project";
    targetTitle?: string;
  }) {
    return api("/api/donations", {
      method: "POST",
      body: JSON.stringify({
        org_id: Number(donation.org),
        amount: donation.amount,
        target_id: donation.target ? Number(donation.target) : null,
        target_kind: donation.targetKind,
        target_title: donation.targetTitle,
      }),
    });
  },

  /** Usuário: inscreve-se em uma oportunidade de voluntariado. */
  registerVolunteer(opportunityId: string) {
    return api(`/api/opportunities/${opportunityId}/register`, {
      method: "POST",
    });
  },

  /** Usuário: favorita ou desfavorita uma ONG (POST adiciona, DELETE remove). */
  toggleFavorite(orgId: string, isFavorite: boolean) {
    return api(`/api/me/favorites/${orgId}`, {
      method: isFavorite ? "DELETE" : "POST",
    });
  },

  /** Qualquer conta: altera nome, e-mail, cidade, foto ou preferência de notificações. */
  /** Exclui a própria conta (LGPD). */
  async deleteAccount(password: string, googleCredential?: string) {
    const payload = await api<{ message: string }>("/auth/me", {
      method: "DELETE",
      body: JSON.stringify(
        googleCredential ? { google_credential: googleCredential } : { password },
      ),
    });
    clearToken(); 
    return payload;
  },

  updateProfile(values: {
    name?: string;
    email?: string;
    city?: string;
    state?: string;
    cep?: string;
    phone?: string;
    photo?: string;
    notifications?: boolean;
  }) {
    return api("/auth/me", { method: "PUT", body: JSON.stringify(values) });
  },

  async changePassword(password: string) {
    const payload = await api<{ access_token: string }>("/auth/password", {
      method: "PUT",
      body: JSON.stringify({ password }),
    });
    replaceToken(payload.access_token);
    return payload;
  },

  /** Formas de receber o código que o servidor consegue usar agora. */
  recoveryChannels() {
    return api<Record<RecoveryChannel, boolean>>("/auth/canais-recuperacao");
  },

  /** Pede o código de recuperação: por e-mail, SMS ou WhatsApp da conta. */
  requestPasswordReset(email: string, canal: RecoveryChannel = "email") {
    return api<{ message: string }>("/auth/forgot", {
      method: "POST",
      body: JSON.stringify({ email, canal }),
    });
  },

  resetPassword(email: string, code: string, password: string) {
    return api<{ message: string }>("/auth/reset", {
      method: "POST",
      body: JSON.stringify({ email, code, password }),
    });
  },

  markNotificationsRead() {
    return api("/api/me/notifications/read", { method: "POST" });
  },

  /** ONG: atualiza os dados públicos da organização. */
  updateOng(values: Partial<Organization>) {
    return api("/api/ong/profile", {
      method: "PUT",
      body: JSON.stringify(values),
    });
  },

  /** ONG: cria (sem id) ou edita (com id) uma necessidade, projeto ou oportunidade. */
  saveItem(
    type: "needs" | "projects" | "opportunities",
    values: Partial<FundingItem> | Partial<Opportunity>,
    id?: string,
  ) {
    return api(id ? `/api/ong/${type}/${id}` : `/api/ong/${type}`, {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(values),
    });
  },

  /** ONG: o servidor tem chave de IA configurada? */
  aiStatus() {
    return api<{ configurada: boolean }>("/api/ong/ia/status");
  },

  /** ONG: pede um texto ao Assistente de Escrita com IA (o LLM roda no backend). */
  /** Ajuda da IA no cadastro da ONG (sem login): melhora ou corrige o texto de um campo. */
  aiSignupHelp(request: {
    tarefa: "melhorar" | "revisar";
    campo: string;
    texto: string;
    contexto: {
      nome?: string;
      causa?: string;
      cidade?: string;
      estado?: string;
    };
  }) {
    return api<AiResult>("/api/ong/ia/cadastro", {
      method: "POST",
      body: JSON.stringify(request),
    });
  },

  /** ONG logada: a mesma ajuda por campo, na tela "Editar minha ONG". */
  aiProfileHelp(request: {
    tarefa: "melhorar" | "revisar";
    campo: string;
    texto: string;
  }) {
    return api<AiResult>("/api/ong/ia/campo", {
      method: "POST",
      body: JSON.stringify(request),
    });
  },

  aiWrite(request: {
    tarefa: AiTask;
    texto: string;
    canal: AiChannel;
    tom: AiTone;
  }) {
    return api<AiResult>("/api/ong/ia/escrever", {
      method: "POST",
      body: JSON.stringify(request),
    });
  },

  /** ONG: confirma (ou não) que o Pix de uma doação chegou na conta dela. */
  reviewDonation(id: string, status: Exclude<DonationStatus, "pendente">) {
    return api(`/api/ong/donations/${id}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
  },

  /** ONG: muda o status de um voluntário (Inscrito, Concluído, Encerrado). */
  updateRegistration(id: string, status: string) {
    return api(`/api/ong/registrations/${id}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
  },
};
