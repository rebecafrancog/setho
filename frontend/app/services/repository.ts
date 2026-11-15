import type {Account, SethoDatabase} from '../models/setho';
import {api, clearToken, getToken, replaceToken, setToken, sid} from './api';

export type AiTask = 'divulgar' | 'revisar' | 'melhorar';
export type AiChannel = 'instagram' | 'whatsapp' | 'site';
export type AiTone = 'acolhedor' | 'animado' | 'formal';
/** Formato fixo devolvido pelo backend (structured output do LLM). */
export type AiResult = {
  texto: string;
  alteracoes: {antes: string; depois: string; motivo: string}[];
  dicas: string[];
  modelo: string;
  uso: {entrada: number; saida: number};
};

function mapUser(user: any, remember = true): Account {
  return {
    id: sid(user.id),
    name: user.name,
    email: user.email,
    password: '',
    city: user.city,
    state: user.state || '',
    cep: user.cep || '',
    phone: user.phone || '',
    role: user.role,
    org: user.org != null ? sid(user.org) : undefined,
    photo: user.photo,
    remember,
    notifications: user.notifications !== false,
    supporter: user.supporter === true,
  };
}

function mapOrg(org: any) {
  return {...org, id: sid(org.id), user_id: sid(org.user_id)};
}

function mapItem(item: any) {
  return {
    ...item,
    id: sid(item.id),
    org: sid(item.org ?? item.org_id),
  };
}

function mapDonation(item: any) {
  return {
    ...item,
    id: sid(item.id),
    org: sid(item.org),
    user: sid(item.user),
    target: item.target != null ? sid(item.target) : undefined,
  };
}

function mapRegistration(item: any) {
  return {
    ...item,
    id: sid(item.id),
    user: sid(item.user),
    opportunity: sid(item.opportunity),
    org: sid(item.org),
  };
}

function mapNotice(item: any) {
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

/**
 * O repositório agora lê o banco via API. O save() antigo do localStorage
 * saiu de cena: cada ação (doar, cadastrar, etc.) chama o endpoint certo.
 */
export const repository = {
  async load(remember = true): Promise<SethoDatabase> {
    try {
      const [orgs, needs, projects, opportunities] = await Promise.all([
        api<any[]>('/api/orgs'),
        api<any[]>('/api/needs'),
        api<any[]>('/api/projects'),
        api<any[]>('/api/opportunities'),
      ]);

      const data: SethoDatabase = {
        ...empty,
        orgs: orgs.map(mapOrg),
        needs: needs.map(mapItem),
        projects: projects.map(mapItem),
        opportunities: opportunities.map(mapItem),
      };

      if (!getToken()) return data;

      try {
        const me = await api<any>('/auth/me');
        data.session = mapUser(me, remember);
        data.accounts = [data.session];
        data.notifications = (await api<any[]>('/api/me/notifications')).map(mapNotice);

        if (me.role === 'user') {
          data.donations = (await api<any[]>('/api/donations/me')).map(mapDonation);
          data.registrations = (await api<any[]>('/api/me/registrations')).map(mapRegistration);
          const favorites = await api<any[]>('/api/me/favorites');
          data.favorites = favorites.map((org) => sid(org.id));
        } else {
          const own = await api<any>('/api/ong/profile').catch(() => null);
          if (own) {
            const mapped = mapOrg(own);
            if (!data.orgs.some((org) => org.id === mapped.id)) data.orgs.push(mapped);
            data.session.org = mapped.id;
          }
          data.donations = (await api<any[]>('/api/ong/donations')).map(mapDonation);
          data.registrations = (await api<any[]>('/api/ong/registrations')).map(mapRegistration);
        }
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
    const payload = await api<{access_token: string; user: any}>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({email, password}),
    });
    setToken(payload.access_token, remember);
    return mapUser(payload.user, remember);
  },

  async registerUser(values: {name: string; email: string; password: string; city: string; state: string; cep: string; phone: string}, remember = true) {
    const payload = await api<{access_token: string; user: any}>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({...values, role: 'user'}),
    });
    setToken(payload.access_token, remember);
    return mapUser(payload.user, remember);
  },

  async registerOng(values: any, remember = true) {
    const payload = await api<{access_token: string; user: any}>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({
        name: values.responsible,
        email: values.email,
        password: values.password,
        city: values.city,
        state: values.state,
        cep: values.cep,
        phone: values.phone,
        role: 'ong',
      }),
    });
    setToken(payload.access_token, remember);
    await api('/api/ong/profile', {
      method: 'POST',
      body: JSON.stringify({
        name: values.name,
        city: values.city,
        district: values.district,
        category: values.category,
        description: values.description,
        mission: values.mission,
        history: values.history,
        mainNeeds: values.mainNeeds,
        image: values.image || '/setho.jpeg',
        cnpj: values.cnpj,
        phone: values.phone,
        address: values.address,
        state: values.state,
        cep: values.cep,
      }),
    });
    return mapUser({...payload.user, role: 'ong'}, remember);
  },

  async completeOngProfile(values: any) {
    return api('/api/ong/profile', {
      method: 'POST',
      body: JSON.stringify({
        name: values.name,
        city: values.city,
        district: values.district,
        category: values.category,
        description: values.description,
        mission: values.mission,
        history: values.history,
        mainNeeds: values.mainNeeds,
        image: values.image || '/setho.jpeg',
        cnpj: values.cnpj,
        phone: values.phone,
        address: values.address,
        state: values.state,
        cep: values.cep,
      }),
    });
  },

  logout() {
    clearToken();
  },

  // ------------------------------------------------------------------
  // Ações de escrita. Cada método chama UM endpoint do Flask.
  // Depois de chamar, a tela executa load() de novo (refresh), assim o
  // que aparece na tela é sempre o que está salvo no banco.
  // ------------------------------------------------------------------

  /** Usuário: registra uma doação (Pix simulado) em POST /api/donations. */
  donate(donation: {org: string; amount: number; target?: string; targetKind?: 'need' | 'project'; targetTitle?: string}) {
    return api('/api/donations', {
      method: 'POST',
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
    return api(`/api/opportunities/${opportunityId}/register`, {method: 'POST'});
  },

  /** Usuário: favorita ou desfavorita uma ONG (POST adiciona, DELETE remove). */
  toggleFavorite(orgId: string, isFavorite: boolean) {
    return api(`/api/me/favorites/${orgId}`, {method: isFavorite ? 'DELETE' : 'POST'});
  },

  /** Qualquer conta: altera nome, e-mail, cidade, foto ou preferência de notificações. */
  updateProfile(values: {name?: string; email?: string; city?: string; state?: string; cep?: string; phone?: string; photo?: string; notifications?: boolean}) {
    return api('/auth/me', {method: 'PUT', body: JSON.stringify(values)});
  },

  // Trocar a senha encerra as sessões nos outros aparelhos; o backend devolve
  // um token novo para ESTE aparelho continuar logado.
  async changePassword(password: string) {
    const payload = await api<{access_token: string}>('/auth/password', {method: 'PUT', body: JSON.stringify({password})});
    replaceToken(payload.access_token);
    return payload;
  },

  // Recuperação de senha: 1) pede o código por e-mail; 2) código + senha nova.
  requestPasswordReset(email: string) {
    return api<{message: string}>('/auth/forgot', {method: 'POST', body: JSON.stringify({email})});
  },

  resetPassword(email: string, code: string, password: string) {
    return api<{message: string}>('/auth/reset', {method: 'POST', body: JSON.stringify({email, code, password})});
  },

  markNotificationsRead() {
    return api('/api/me/notifications/read', {method: 'POST'});
  },

  /** ONG: atualiza os dados públicos da organização. */
  updateOng(values: any) {
    return api('/api/ong/profile', {method: 'PUT', body: JSON.stringify(values)});
  },

  /**
   * ONG: cria (sem id) ou edita (com id) uma necessidade, projeto ou oportunidade.
   * O tipo vira parte da URL: /api/ong/needs, /api/ong/projects, /api/ong/opportunities.
   */
  saveItem(type: 'needs' | 'projects' | 'opportunities', values: any, id?: string) {
    return api(id ? `/api/ong/${type}/${id}` : `/api/ong/${type}`, {
      method: id ? 'PUT' : 'POST',
      body: JSON.stringify(values),
    });
  },

  /** ONG: o servidor tem chave de IA configurada? */
  aiStatus() {
    return api<{configurada: boolean}>('/api/ong/ia/status');
  },

  /** ONG: pede um texto ao Assistente de Escrita com IA (o LLM roda no backend). */
  /** Ajuda da IA no cadastro da ONG (sem login): melhora ou corrige o texto de um campo. */
  aiSignupHelp(request: {tarefa: 'melhorar' | 'revisar'; campo: string; texto: string; contexto: {nome?: string; causa?: string; cidade?: string; estado?: string}}) {
    return api<AiResult>('/api/ong/ia/cadastro', {method: 'POST', body: JSON.stringify(request)});
  },

  aiWrite(request: {tarefa: AiTask; texto: string; canal: AiChannel; tom: AiTone}) {
    return api<AiResult>('/api/ong/ia/escrever', {method: 'POST', body: JSON.stringify(request)});
  },

  /** ONG: muda o status de um voluntário (Inscrito, Concluído, Encerrado). */
  updateRegistration(id: string, status: string) {
    return api(`/api/ong/registrations/${id}`, {method: 'PUT', body: JSON.stringify({status})});
  },
};
