"use client";
import { Fragment, useEffect, useState, type ReactNode } from "react";
import {
  Heart,
  Search,
  HandHeart,
  UserRound,
  Bell,
  MapPin,
  CalendarDays,
  Check,
  Building2,
  Plus,
  LogOut,
  ChevronRight,
  Sprout,
  LockKeyhole,
  Camera,
  Users,
  Copy,
  Sparkles,
  MessageCircle,
  BadgeCheck,
  ShieldCheck,
  Trash2,
  type LucideIcon,
} from "lucide-react";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { Switch } from "@/components/ui/switch";
import { toast } from "sonner";
import { seed, repository, categories } from "./data";
import {
  money,
  date,
  DOACAO_MAXIMA,
  mascaraReais,
  valorDoTexto,
} from "./utilitarios/formatters";
import { Form, Choice, field } from "./forms";
import type {
  Account,
  AccountRole,
  Donation,
  FundingItem,
  Opportunity,
  Organization,
  PendingDonation,
  SethoDatabase,
} from "./modelos/setho";
import { donationStatusLabel, isConfirmed } from "./modelos/setho";
import { errorMessage } from "./utilitarios/errors";
import { pixCopiaECola, tipoDaChavePix, erroNaChavePix } from "./utilitarios/pix";
import { PixQrCode } from "./componentes/pix/pix-qr-code";
import { SupporterPage } from "./componentes/apoio/supporter-page";
import { AdminPanel } from "./componentes/admin/admin-panel";
import type { GoogleSignup, OngSignup } from "./servicos/repository";
import { GoogleButton } from "./componentes/autenticacao/google-button";
import {
  ConfirmarEmail,
  type ConfirmacaoPendente,
} from "./componentes/autenticacao/confirmar-email";
import { accountHome, allowedAccountRoute } from "./auth";
import { Checkbox } from "@/components/ui/checkbox";
import {
  OrganizationIdentity,
  OrganizationCard,
  OpportunityCard,
  FilterChips,
  ImpactStrip,
  DonationHistoryCard,
  NoticeCard,
  SupporterBadge,
  TeamBadge,
  donationCode,
  periodoDaVaga,
  type StatItem,
} from "./user-ui";
import { useHashRoute, go } from "./hooks/use-hash-route";
import { empty, link, title } from "./componentes/comum/page-elements";
import { AppShell } from "./componentes/estrutura/app-shell";
import { WritingAssistant } from "./componentes/ia/writing-assistant";
import { FieldAssistant } from "./componentes/ia/field-assistant";
import { PasswordRecovery } from "./componentes/autenticacao/password-recovery";
import {
  ESTADOS,
  buscarCidades,
  formatarTelefone,
  linkWhatsApp,
} from "./utilitarios/brasil";
/** Ícone, texto e rota: itens de menus e atalhos. */
type IconLink = [Icon: LucideIcon, text: string, route: string];
type ItemType = "needs" | "projects" | "opportunities";
const itemTypes: ItemType[] = ["needs", "projects", "opportunities"];

/** API experimental do navegador para expor ferramentas a agentes de IA. */
type ModelContext = {
  registerTool?: (
    tool: object,
    options: { signal: AbortSignal },
  ) => unknown;
};

export default function App() {
  const route = useHashRoute();
  const [db, setDb] = useState<SethoDatabase>(seed),
    [ready, setReady] = useState(false),
    [query, setQuery] = useState(""),
    [uf, setUf] = useState(""),
    [city, setCity] = useState("all"),
    [district, setDistrict] = useState("all"),
    // Cidades do IBGE e o estado a que elas pertencem.
    [cidadesDoEstado, setCidadesDoEstado] = useState({
      uf: "",
      lista: [] as string[],
    }),
    [cat, setCat] = useState("all"),
    [day, setDay] = useState(""),
    [amount, setAmount] = useState("50"),
    [customAmount, setCustomAmount] = useState(""),
    [step, setStep] = useState(1),
    [draft, setDraft] = useState<Partial<OngSignup>>({}),
    [activityStatus, setActivityStatus] = useState("all"),
    [noticeType, setNoticeType] = useState("all"),
    [remember, setRemember] = useState(true),
    [checkout, setCheckout] = useState<PendingDonation | null>(null),
    [googleSignup, setGoogleSignup] = useState<GoogleSignup | null>(null),
    // Cadastro aguardando o código enviado ao e-mail (e os dados já digitados).
    [confirmacaoEmail, setConfirmacaoEmail] = useState<ConfirmacaoPendente | null>(null),
    [rascunhoCadastro, setRascunhoCadastro] = useState<Record<string, string>>({}),
    [completedDonation, setCompletedDonation] = useState<Donation | null>(
      null,
    );
  useEffect(() => {
    let active = true;
    void (async () => {
      const data = await repository.load();
      if (!active) return;
      setDb(data);
      try {
        setCheckout(
          JSON.parse(sessionStorage.getItem("setho-checkout") || "null"),
        );
      } catch {}
      setReady(true);
    })();
    return () => {
      active = false;
    };
  }, []);
  const [filterRoute, setFilterRoute] = useState(route);
  if (filterRoute !== route) {
    setFilterRoute(route);
    setQuery("");
    setUf("");
    setCity("all");
    setDistrict("all");
    setCat("all");
    setDay("");
  }
  const refresh = async () => {
    const data = await repository.load(remember);
    setDb(data);
    return data;
  };
  const run = async (action: () => Promise<unknown>, success?: string) => {
    try {
      await action();
      await refresh();
      if (success) toast.success(success);
      return true;
    } catch (e) {
      toast.error(errorMessage(e, "Não foi possível concluir esta ação."));
      return false;
    }
  };
  const loggedIn = Boolean(db.session),
    role = db.session?.role;
  useEffect(() => {
    if (!loggedIn) return;
    const ctx = (document as Document & { modelContext?: ModelContext })
      .modelContext;
    if (!ctx?.registerTool) return;
    const life = new AbortController();
    Promise.resolve(
      ctx.registerTool(
        {
          name: "search_setho_organizations",
          description: "Busca ONGs cadastradas no SETHO, sem alterar dados.",
          inputSchema: {
            type: "object",
            properties: { query: { type: "string" } },
            required: ["query"],
            additionalProperties: false,
          },
          annotations: { readOnlyHint: true },
          execute: ({ query }: { query: unknown }) => {
            if (typeof query !== "string") throw Error("Busca inválida");
            return db.orgs
              .filter((o) =>
                o.name.toLowerCase().includes(query.toLowerCase()),
              )
              .map(({ id, name, city, category }) => ({
                id,
                name,
                city,
                category,
              }));
          },
        },
        { signal: life.signal },
      ),
    ).catch(() => {});
    return () => life.abort();
  }, [db.orgs, loggedIn]);
  const user = db.session,
    admin = user?.role === "ong",
    own = db.orgs.find((o) => o.id === user?.org),
    [page, id, arg] = route.split("/");
  const ufDaPessoa =
    user?.state && db.orgs.some((o) => o.state === user.state)
      ? user.state
      : "all";
  const ufAtivo = uf || ufDaPessoa;
  // Cidades do IBGE do estado escolhido. Em "Todo o Brasil" não busca:
  // seriam 5.570 cidades numa lista só.
  useEffect(() => {
    if (ufAtivo === "all") return;
    let atual = true; // ignora a resposta se a pessoa trocar de estado antes
    buscarCidades(ufAtivo)
      .then((lista) => atual && setCidadesDoEstado({ uf: ufAtivo, lista }))
      .catch(() => {}); // IBGE fora: fica só com as cidades das ONGs
    return () => {
      atual = false;
    };
  }, [ufAtivo]);
  const nomeDoEstado = (sigla: string) =>
    ESTADOS.find((e) => e.sigla === sigla)?.nome || sigla;
  const org = db.orgs.find((o) => o.id === id),
    orgName = (id: string) =>
      db.orgs.find((o) => o.id === id)?.name || "ONG";
  useEffect(() => {
    if (!ready) return;
    if (!loggedIn) {
      if (
        ![
          "",
          "entrar",
          "cadastro",
          "cadastro-ong",
          "recuperar",
          "tenho-ong",
          "apoiar",
        ].includes(location.hash.replace(/^#\/?/, "").split("/")[0])
      )
        go("entrar");
      return;
    }
    if (!role) return;
    const target = allowedAccountRoute(route, role);
    if (target !== route) go(target);
  }, [ready, route, loggedIn, role]);
  const mineDon = db.donations.filter((d) => d.user === user?.id),
    mineConfirmed = mineDon.filter(isConfirmed),
    mineReg = db.registrations.filter((r) => r.user === user?.id);
  const requireLogin = () => {
    if (!user || admin) {
      if (admin)
        toast.info(
          "Entre com uma conta de usuário para doar ou se voluntariar.",
        );
      go("entrar");
      return false;
    }
    return true;
  };
  const finishLogin = async (account: Account) => {
    await refresh();
    sessionStorage.removeItem("setho-return");
    go(accountHome(account.role));
  };
  // Entrou pelo login de um perfil com uma conta do outro: entra mesmo assim e avisa.
  const avisarPerfilDiferente = (account: Account, perfil?: AccountRole) => {
    if (perfil && account.role !== perfil)
      toast.info(
        account.role === "ong"
          ? "Esta é uma conta de ONG: você entrou no painel da organização."
          : "Esta é uma conta de voluntário: você entrou na área de voluntário.",
      );
  };
  const enterWithGoogle = async (credential: string, perfil?: AccountRole) => {
    const result = await repository.loginGoogle(credential, remember);
    if ("account" in result) {
      setGoogleSignup(null);
      avisarPerfilDiferente(result.account, perfil);
      await finishLogin(result.account);
      return;
    }
    setGoogleSignup(result.signup);
    go(perfil === "ong" ? "cadastro-ong" : "cadastro");
  };
  const deleteMyAccount = async (password: string, googleCredential?: string) => {
    if (
      !window.confirm(
        "Tem certeza? A sua conta será excluída e isso não pode ser desfeito.",
      )
    )
      return;
    await repository.deleteAccount(password, googleCredential);
    await refresh();
    toast.success("Sua conta foi excluída. Obrigado por ter feito parte do SETHO.");
    go("");
  };
  const stats = (items: StatItem[]) => (
    <div className="stats">
      {items.map(([v, l]) => (
        <div key={l}>
          <b>{v}</b>
          <span>{l}</span>
        </div>
      ))}
    </div>
  );
  const cards = (list: Organization[], compact = false) =>
    list.length ? (
      <div className="responsive-card-grid">
        {list.map((o) => (
          <OrganizationCard
            key={o.id}
            org={o}
            compact={compact}
            favorite={db.favorites.includes(o.id)}
            onFavorite={() => {
              if (!user || admin) {
                toast.info(
                  "Entre com uma conta de usuário para favoritar ONGs.",
                );
                return;
              }
              void run(() =>
                repository.toggleFavorite(o.id, db.favorites.includes(o.id)),
              );
            }}
          />
        ))}
      </div>
    ) : (
      empty("Nenhuma ONG encontrada")
    );
  const opportunities = (list: Opportunity[]) =>
    list.length ? (
      <div className="responsive-card-grid">
        {list.map((v) => (
          <OpportunityCard
            key={v.id}
            item={v}
            org={db.orgs.find((o) => o.id === v.org)}
            available={Math.max(0, v.available_slots ?? Number(v.slots))}
          />
        ))}
      </div>
    ) : (
      empty("Nenhuma oportunidade encontrada")
    );
  const funding = (
    list: FundingItem[],
    type: "needs" | "projects",
    detail = false,
  ) =>
    list.length ? (
      <div className={detail ? "" : "responsive-card-grid"}>
        {list.map((n) => (
          <article className="card" key={n.id}>
            <span className="tag">{n.status}</span>
            <h2>{n.title}</h2>
            {n.image && n.image !== "/setho.jpeg" && (
              <img className="content-image" src={n.image} alt={n.title} />
            )}
            <p>{n.description}</p>
            <div className="between">
              <b>{money(Number(n.raised))}</b>
              <small>de {money(Number(n.goal))}</small>
            </div>
            <Progress
              value={Math.min(100, (n.raised / n.goal) * 100)}
              className="fund-progress"
            />
            <div className="between">
              <small>{Math.round((n.raised / n.goal) * 100)}% alcançado</small>
              <small>Até {date(n.deadline)}</small>
            </div>
            {!detail &&
              link(
                (type === "projects" ? "projeto/" : "necessidade/") + n.id,
                type === "projects" ? "Ver projeto" : "Quero ajudar",
                "secondary",
              )}
            {admin &&
              n.org === own?.id &&
              link(
                "editar/" + type + "/" + n.id,
                "Editar " + (type === "projects" ? "projeto" : "necessidade"),
                "secondary",
              )}
            {admin &&
              n.org === own?.id &&
              link(
                "assistente/" + type + "/" + n.id,
                <>
                  <Sparkles size={16} />
                  Divulgar com IA
                </>,
                "text-link",
              )}
          </article>
        ))}
      </div>
    ) : (
      empty("Nenhum cadastro por enquanto")
    );
  const filters = (vol = false) => (
    <div className="compact-filters">
      <label className="search">
        <Search size={18} />
        <input
          aria-label="Buscar"
          placeholder={vol ? "Buscar oportunidade..." : "Buscar ONG..."}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </label>
      <div className="filter-grid">
        <Choice
          label="Estado"
          value={ufAtivo}
          onChange={(v: string) => {
            setUf(v);
            setCity("all");
            setDistrict("all");
          }}
          options={[
            { value: "all", label: "Todo o Brasil" },
            ...ESTADOS.map((e) => ({ value: e.sigla, label: e.nome })),
          ]}
        />
        <Choice
          label="Cidade"
          value={city}
          onChange={(v: string) => {
            setCity(v);
            setDistrict("all");
          }}
          options={[
            { value: "all", label: "Cidade" },
            // Cidades do IBGE + cidades das ONGs (o Set tira as repetidas).
            ...Array.from(
              new Set([
                // Só usa a lista se ela for do estado escolhido agora.
                ...(cidadesDoEstado.uf === ufAtivo ? cidadesDoEstado.lista : []),
                ...db.orgs
                  .filter((o) => ufAtivo === "all" || o.state === ufAtivo)
                  .map((o) => o.city)
                  .filter((c) => !!c),
              ]),
            ).sort((a, b) => a.localeCompare(b, "pt-BR")),
          ]}
        />
        <Choice
          label="Bairro"
          value={district}
          onChange={setDistrict}
          options={[
            { value: "all", label: "Bairro" },
            ...Array.from(
              new Set(
                db.orgs
                  .filter(
                    (o) =>
                      (ufAtivo === "all" || o.state === ufAtivo) &&
                      (city === "all" || o.city === city),
                  )
                  .map((o) => o.district)
                  .filter((d) => !!d),
              ),
            ),
          ]}
        />
        <Choice
          label="Categoria"
          value={cat}
          onChange={setCat}
          options={[{ value: "all", label: "Categoria" }, ...categories]}
        />
      </div>
      {vol ? (
        <label className="field date-filter">
          <span>
            <CalendarDays size={14} /> Filtrar por data
          </span>
          <input
            type="date"
            aria-label="Data do voluntariado"
            value={day}
            onChange={(e) => setDay(e.target.value)}
          />
        </label>
      ) : (
        <FilterChips
          label="Causas"
          value={cat}
          onChange={setCat}
          items={[
            { value: "all", label: "Todas" },
            ...categories.map((c) => ({ value: c, label: c })),
          ]}
        />
      )}
      {ufAtivo !== "all" && !uf && (
        <p className="note filter-hint">
          Mostrando o que há em {nomeDoEstado(ufAtivo)}, onde você mora.
          Escolha <b>Todo o Brasil</b> no filtro de estado para ver tudo.
        </p>
      )}
      {(query ||
        ufAtivo !== "all" ||
        city !== "all" ||
        district !== "all" ||
        cat !== "all" ||
        day) && (
        <button
          className="text-button"
          onClick={() => {
            setQuery("");
            setUf("all");
            setCity("all");
            setDistrict("all");
            setCat("all");
            setDay("");
          }}
        >
          Limpar filtros
        </button>
      )}
    </div>
  );
  const match = (o?: Partial<Organization>) =>
    !!o &&
    (ufAtivo === "all" || o.state === ufAtivo) &&
    (city === "all" || o.city === city) &&
    (district === "all" || o.district === district) &&
    (cat === "all" || o.category === cat);
  const history = (list: Donation[]) =>
    list.length ? (
      <div className="responsive-card-grid">
        {list.map((d) =>
          !admin ? (
            <DonationHistoryCard
              key={d.id}
              donation={d}
              org={db.orgs.find((o) => o.id === d.org)}
              money={money}
            />
          ) : (
            <div className="card" key={d.id}>
              <div className="between">
                <b>{d.donorName || orgName(d.org)}</b>
                <b>{money(d.amount)}</b>
              </div>
              <p>{d.targetTitle || "Apoio à organização"}</p>
              <small>
                {d.date} ·{" "}
                <span className={"status-badge status-doacao-" + d.status}>
                  {donationStatusLabel[d.status]}
                </span>
              </small>
            </div>
          ),
        )}
      </div>
    ) : (
      empty("Nenhuma doação por enquanto")
    );
  let body: ReactNode;
  const publicPages = [
    "",
    "entrar",
    "cadastro",
    "cadastro-ong",
    "recuperar",
    "tenho-ong",
    "apoiar",
  ];
  if (!user && !publicPages.includes(page)) {
    body = (
      <>
        {title(
          "Entre para continuar",
          "Acesse sua conta para fazer parte da comunidade SETHO.",
        )}
        {link("entrar", "Entrar")}
        {link("", "Conhecer o SETHO", "secondary")}
      </>
    );
  } else if (!page) {
    body = (
      <>
        <section className="welcome-hero">
          <h1>
            Juntos podemos
            <br />
            transformar
            <br />
            realidades.
          </h1>
          <p>
            Encontre ONGs, apoie projetos,
            <br />
            faça uma doação ou ofereça seu
            <br />
            tempo como voluntário.
          </p>
          <img
            className="welcome-photo"
            src="/community.jpg"
            alt="Voluntários plantando uma muda em comunidade"
          />
          <div className="welcome-actions">
            {user ? (
              <>
                {link("ongs", "Quero ajudar")}
                {link("tenho-ong", "Tenho uma ONG", "secondary")}
              </>
            ) : (
              <>
                <p className="login-choices-title">Como você quer entrar?</p>
                <div className="login-choices">
                  <a className="login-choice" href="#/entrar/voluntario">
                    <HandHeart aria-hidden="true" />
                    <span>
                      <b>Sou voluntário</b>
                      <small>Doar e participar de ações</small>
                    </span>
                  </a>
                  <a className="login-choice" href="#/entrar/ong">
                    <Building2 aria-hidden="true" />
                    <span>
                      <b>Sou uma ONG</b>
                      <small>Publicar vagas e receber doações</small>
                    </span>
                  </a>
                </div>
                <p className="login-choices-signup">
                  Ainda não tem conta? <a href="#/cadastro">Criar conta de voluntário</a> ·{" "}
                  <a href="#/cadastro-ong">Cadastrar minha ONG</a>
                </p>
              </>
            )}
          </div>
        </section>
        <section className="about-setho">
          <h2>O bem cresce quando a gente se une.</h2>
          <p>
            O SETHO conecta pessoas e organizações para construir um futuro
            melhor, um gesto de cada vez.
          </p>
          <h2>Como funciona</h2>
          {[
            "Encontre uma ONG",
            "Conheça sua causa",
            "Escolha como ajudar",
            "Faça parte da transformação",
          ].map((x, i) => (
            <div className="step" key={x}>
              <span>0{i + 1}</span>
              <b>{x}</b>
            </div>
          ))}
        </section>
        <section>
          <h2>Você pode ajudar de várias formas</h2>
          <div className="ways">
            {(
              [
                [Heart, "Doar", "Cada gesto conta."],
                [HandHeart, "Oferecer tempo", "Seu tempo transforma."],
                [Sprout, "Apoiar projetos", "Cultive uma causa."],
              ] satisfies IconLink[]
            ).map(([Icon, t, sub]) => (
              <div key={t}>
                <Icon size={23} />
                <b>{t}</b>
                <small>{sub}</small>
              </div>
            ))}
          </div>
        </section>
      </>
    );
  } else if (page === "ongs") {
    const list = db.orgs.filter(
      (o) =>
        match(o) &&
        (o.name + " " + o.description)
          .toLowerCase()
          .includes(query.toLowerCase()),
    );
    body = (
      <>
        {title("Encontre uma ONG")}
        {filters()}
        <small className="result-count">
          {list.length} organizações encontradas
        </small>
        {cards(list)}
      </>
    );
  } else if (page === "voluntariado") {
    const list = db.opportunities.filter(
      (v) =>
        v.status !== "Encerrado" &&
        (!id || v.org === id) &&
        match({
          ...db.orgs.find((o) => o.id === v.org),
          category: v.category,
        }) &&
        (!day || v.date === day) &&
        (v.title + " " + orgName(v.org))
          .toLowerCase()
          .includes(query.toLowerCase()),
    );
    body = (
      <>
        {title("Voluntariado")}
        {filters(true)}
        {opportunities(list)}
      </>
    );
  } else if (page === "ong" && org) {
    body = (
      <>
        <div className="cause-cover">
          <img
            src={org.cover || "/community.jpg"}
            alt="Pessoas colaborando em uma ação comunitária"
          />
        </div>
        <OrganizationIdentity org={org} />
        <p className="cause-intro">{org.description}</p>
        <Tabs defaultValue="sobre">
          <TabsList className="ong-tabs">
            {["Sobre", "Necessidades", "Projetos", "Voluntariado"].map((t) => (
              <TabsTrigger key={t} value={t.toLowerCase()}>
                {t}
              </TabsTrigger>
            ))}
          </TabsList>
          <div className="cause-actions">
            {link(
              "doar/" + id,
              <>
                <Heart size={18} />
                Doar
              </>,
            )}
            {link("voluntariado/" + id, "Quero ser voluntário", "secondary")}
            {linkWhatsApp(org.phone) && (
              <a
                className="secondary whatsapp-link"
                href={
                  linkWhatsApp(
                    org.phone,
                    "Olá! Vi a " +
                      org.name +
                      " no SETHO e gostaria de mais informações.",
                  )!
                }
                target="_blank"
                rel="noopener noreferrer"
              >
                <MessageCircle size={18} />
                Falar no WhatsApp
              </a>
            )}
          </div>
          <TabsContent value="sobre">
            <h2>Sobre a ONG</h2>
            <p>{org.history}</p>
            <h3>Nossa missão</h3>
            <p>{org.mission}</p>
            {org.mainNeeds && (
              <>
                <h3>Principais necessidades</h3>
                <ul className="main-needs">
                  {String(org.mainNeeds)
                    .split("\n")
                    .map((l: string) => l.replace(/^\s*[-•*]\s*/, "").trim())
                    .filter(Boolean)
                    .map((l: string) => (
                      <li key={l}>{l}</li>
                    ))}
                </ul>
              </>
            )}
            <div className="values-line">
              <Sprout size={20} />
              <span>Respeito, solidariedade, inclusão e esperança.</span>
            </div>
          </TabsContent>
          <TabsContent value="necessidades">
            {funding(
              db.needs.filter((n) => n.org === id),
              "needs",
            )}
          </TabsContent>
          <TabsContent value="projetos">
            {funding(
              db.projects.filter((n) => n.org === id),
              "projects",
            )}
          </TabsContent>
          <TabsContent value="voluntariado">
            {opportunities(
              db.opportunities.filter(
                (n) => n.org === id && n.status !== "Encerrado",
              ),
            )}
          </TabsContent>
        </Tabs>
      </>
    );
  } else if (page === "projetos") {
    body = (
      <>
        {title(
          "Projetos que fazem crescer",
          "Apoie uma transformação desde a raiz.",
        )}
        {funding(db.projects, "projects")}
      </>
    );
  } else if (page === "projeto" || page === "necessidade") {
    const n = db[page === "projeto" ? "projects" : "needs"].find(
      (n) => n.id === id,
    );
    body = n ? (
      <>
        <span className="tag">{orgName(n.org)}</span>
        {title(n.title)}
        {funding([n], page === "projeto" ? "projects" : "needs", true)}
        <h2>Objetivo</h2>
        <p>{n.objective || n.description}</p>
        {n.audience && <p>Público beneficiado: {n.audience}</p>}
        {link("doar/" + n.org + "/" + n.id, "Contribuir agora")}
      </>
    ) : (
      empty("Cadastro não encontrado")
    );
  } else if (page === "doar" && org) {
    const target = [...db.needs, ...db.projects].find((n) => n.id === arg);
    body = (
      <>
        {title("Fazer uma doação")}
        <div className="selected-organization">
          <OrganizationIdentity org={org} small />
        </div>
        <h2>Escolha o valor</h2>
        <div className="donation-amounts">
          {[25, 50, 100, 200].map((v) => (
            <button
              className={!customAmount && amount === String(v) ? "selected" : ""}
              onClick={() => {
                setAmount(String(v));
                setCustomAmount("");
              }}
              key={v}
            >
              {money(v).replace(",00", "")}
            </button>
          ))}
          <label className="custom-amount">
            <span>Outro valor</span>
            <input
              type="text"
              inputMode="decimal"
              aria-label="Outro valor em reais"
              placeholder="R$ 0,00"
              value={customAmount}
              onChange={(e) => {
                const texto = mascaraReais(e.target.value);
                setCustomAmount(texto);
                setAmount(texto ? String(valorDoTexto(texto)) : "");
              }}
            />
          </label>
        </div>
        <h2>Resumo da doação</h2>
        <div className="donation-summary">
          <div>
            <Building2 />
            <span>
              <small>ONG</small>
              {org.name}
            </span>
          </div>
          <div>
            <MapPin />
            <span>
              <small>Projeto/necessidade</small>
              {target?.title || "Apoio à organização"}
            </span>
          </div>
          <div>
            <Heart />
            <span>
              <small>Valor</small>
              <b>{money(Number(amount) || 0)}</b>
            </span>
          </div>
        </div>
        <button
          className="primary"
          onClick={() => {
            const value = Number(amount);
            if (!Number.isFinite(value) || value < 1) {
              toast.error("Informe um valor de pelo menos R$ 1.");
              return;
            }
            if (value > DOACAO_MAXIMA) {
              toast.error("O valor máximo por doação é R$ 100.000,00.");
              return;
            }
            if (!requireLogin()) return;
            const pending = {
              id: crypto.randomUUID(),
              org: id,
              user: user!.id,
              amount: Math.round(value * 100) / 100,
              target: arg,
              targetTitle: target?.title,
            };
            setCheckout(pending);
            sessionStorage.setItem("setho-checkout", JSON.stringify(pending));
            go("pix");
          }}
        >
          Continuar
        </button>
        <p className="note">
          {org.pixKey
            ? "Você vai pagar com Pix direto para a conta da ONG."
            : "Doação simulada. Nenhuma cobrança será feita."}
        </p>
      </>
    );
  } else if (page === "pix") {
    const paymentOrg = db.orgs.find((o) => o.id === checkout?.org);
    const realPix =
      checkout && paymentOrg?.pixKey
        ? pixCopiaECola({
            chave: paymentOrg.pixKey,
            nome: paymentOrg.name,
            cidade: paymentOrg.city,
            valor: checkout.amount,
            identificador: "SETHO" + checkout.id,
          })
        : "";
    const pixCode = realPix || donationCode;
    body =
      checkout && paymentOrg && checkout.user === user?.id ? (
        <>
          {title("Pagamento via Pix")}
          <div className="pix-card">
            <OrganizationIdentity org={paymentOrg} small />
            <div className="pix-value">
              <small>Valor da doação</small>
              <b>{money(checkout.amount)}</b>
            </div>
            {realPix ? (
              <PixQrCode
                codigo={realPix}
                alt={"QR Code Pix para doar a " + paymentOrg.name}
              />
            ) : (
              <img
                className="pix-qr"
                src="/demo-qr.svg"
                alt="QR Code de demonstração, sem valor de pagamento"
              />
            )}
            <span className="pix-caption">
              {realPix
                ? "Pix copia e cola · chave " +
                  tipoDaChavePix(paymentOrg.pixKey!)
                : "Pix demonstrativo"}
            </span>
            <code>{pixCode}</code>
            <button
              className="primary"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(pixCode);
                  toast.success(
                    realPix
                      ? "Código Pix copiado. Cole no app do seu banco."
                      : "Código de demonstração copiado",
                  );
                } catch {
                  toast.error(
                    "Não foi possível copiar. Selecione o código acima.",
                  );
                }
              }}
            >
              <Copy size={16} />
              {realPix ? "Copiar código Pix" : "Copiar código Pix (mock)"}
            </button>
            {realPix ? (
              <p className="note">
                Abra o app do seu banco, escolha <b>Pix → Ler QR Code</b> ou{" "}
                <b>Pix copia e cola</b> e confira se quem recebe é{" "}
                <b>{paymentOrg.name}</b> antes de confirmar.
                <br />O dinheiro vai direto para a conta da ONG: o SETHO não
                recebe nem movimenta o valor.
              </p>
            ) : (
              <p className="note">
                Este é um Pix de demonstração.
                <br />
                Não realize pagamentos reais.
              </p>
            )}
          </div>
          <button
            className="primary"
            onClick={async () => {
              if (!requireLogin()) return;
              const payment: Donation = {
                ...checkout,
                date: new Date().toLocaleDateString("pt-BR"),
                status: realPix ? "pendente" : "confirmada",
              };
              const targetKind = db.projects.some(
                (p) => p.id === payment.target,
              )
                ? "project"
                : "need";
              const saved = await run(() =>
                repository.donate({
                  org: payment.org,
                  amount: payment.amount,
                  target: payment.target,
                  targetKind,
                  targetTitle: payment.targetTitle,
                }),
              );
              if (!saved) return;
              setCompletedDonation(payment);
              setCheckout(null);
              sessionStorage.removeItem("setho-checkout");
              go("sucesso/doacao");
            }}
          >
            {realPix ? "Já fiz o Pix" : "Simular pagamento"}
          </button>
          {realPix && (
            <p className="note">
              Clique depois de pagar no app do banco. A doação aparece no seu
              histórico e passa a contar na meta quando a ONG confirmar que o
              Pix chegou.
            </p>
          )}
        </>
      ) : (
        <>
          {title(
            "Vamos escolher uma causa?",
            "Selecione uma ONG e o valor para iniciar a demonstração.",
          )}
          {link("ongs", "Encontrar uma ONG")}
        </>
      );
  } else if (page === "oportunidade") {
    const v = db.opportunities.find((v) => v.id === id),
      count = v ? Number(v.slots) - Number(v.available_slots ?? v.slots) : 0,
      joined = mineReg.some((r) => r.opportunity === id),
      vo = db.orgs.find((o) => o.id === v?.org),
      dona = admin && !!own && v?.org === own.id,
      encerrada = v?.status === "Encerrado",
      whatsappOng = vo ? linkWhatsApp(vo.phone, "Olá! Vi a vaga \"" + (v?.title ?? "") + "\" no SETHO e gostaria de mais informações.") : null;
    body =
      v && vo ? (
        <>
          <div className="cause-cover">
            <img
              src={v.image || vo.cover || "/community.jpg"}
              alt="Ação de voluntariado na comunidade"
            />
          </div>
          <OrganizationIdentity org={vo} />
          {title(v.title)}
          <div className="opportunity-facts">
            <p>
              <CalendarDays size={19} />
              {periodoDaVaga(v)}
              <span>·</span>
              {v.time}
            </p>
            <p>
              <MapPin size={19} />
              {v.location}
            </p>
            <p>
              <Users size={19} />
              {Math.max(0, v.slots - count)} vagas disponíveis
            </p>
          </div>
          {encerrada && (
            <p className="note vaga-encerrada">
              Esta vaga foi encerrada pela ONG e não aceita novas inscrições.
            </p>
          )}
          <p>{v.description}</p>
          <h2>Contato da ONG</h2>
          {whatsappOng ? (
            <a
              className="secondary whatsapp-link"
              href={whatsappOng}
              target="_blank"
              rel="noopener noreferrer"
            >
              <MessageCircle size={18} />
              Falar com a ONG no WhatsApp · {formatarTelefone(vo.phone)}
            </a>
          ) : (
            <p className="note">A ONG ainda não informou um contato.</p>
          )}
          <h2>Requisitos</h2>
          <ul className="requirements">
            {v.requirements
              .split(". ")
              .filter(Boolean)
              .map((r: string) => (
                <li key={r}>{r}</li>
              ))}
          </ul>
          {dona ? (
            <button
              className={encerrada ? "primary" : "secondary"}
              onClick={() => {
                if (
                  !encerrada &&
                  !window.confirm(
                    "Encerrar esta vaga? Ela sai do mural e não aceita novas inscrições. Você pode reabrir depois.",
                  )
                )
                  return;
                void run(
                  () =>
                    repository.saveItem(
                      "opportunities",
                      { status: encerrada ? "Ativo" : "Encerrado" },
                      v.id,
                    ),
                  encerrada ? "Vaga reaberta." : "Vaga encerrada.",
                );
              }}
            >
              {encerrada ? "Reabrir vaga" : "Encerrar vaga"}
            </button>
          ) : (
            <button
              className="primary"
              disabled={joined || encerrada || count >= Number(v.slots)}
              onClick={async () => {
                if (!requireLogin()) return;
                if (await run(() => repository.registerVolunteer(id)))
                  go("sucesso/voluntariado");
              }}
            >
              {joined
                ? "Você já está inscrito"
                : encerrada
                  ? "Vaga encerrada"
                  : count >= v.slots
                    ? "Vagas preenchidas"
                    : "Quero me voluntariar"}
            </button>
          )}
        </>
      ) : (
        empty("Oportunidade não encontrada")
      );
  } else if (page === "sucesso" && id === "doacao" && completedDonation) {
    const receiptOrg = db.orgs.find((o) => o.id === completedDonation.org);
    body = (
      <div className="success donation-success">
        <div className="check">
          <Check size={49} />
        </div>
        {title(
          "Doação realizada! ❤️",
          "Obrigado por fazer parte dessa transformação.",
        )}
        <div className="receipt-card">
          {receiptOrg && <OrganizationIdentity org={receiptOrg} small />}
          <b className="receipt-amount">{money(completedDonation.amount)}</b>
          <p>{completedDonation.targetTitle || "Apoio à organização"}</p>
          <small>
            {receiptOrg?.pixKey
              ? "Registrada · aguardando a ONG confirmar o Pix"
              : "Confirmada · Simulação"}
          </small>
        </div>
        {link("ongs", "Voltar para ONGs")}
        {link("doacoes", "Ver minhas doações", "text-link")}
      </div>
    );
  } else if (page === "sucesso") {
    const opts: Record<string, [string, string, string, string]> = {
      doacao: [
        "Doação realizada!",
        "Obrigado por fazer parte dessa transformação.",
        "ongs",
        "Voltar para ONGs",
      ],
      voluntariado: [
        "Você está inscrito!",
        "Obrigado por oferecer seu tempo para ajudar.",
        "meus-voluntariados",
        "Ver meus voluntariados",
      ],
      ong: [
        "ONG cadastrada com sucesso!",
        "Agora você pode cadastrar projetos, necessidades e oportunidades de voluntariado.",
        "painel",
        "Ir para o painel",
      ],
    };
    const o = opts[id!] || opts.doacao;
    body = (
      <div className="success">
        <div className="check">
          <Check size={42} />
        </div>
        {title(o[0], o[1])}
        {link(o[2], o[3])}
      </div>
    );
  } else if (page === "entrar") {
    // #/entrar/voluntario e #/entrar/ong: login de cada perfil; #/entrar: geral.
    const perfil: AccountRole | undefined =
      id === "ong" ? "ong" : id === "voluntario" ? "user" : undefined;
    body = (
      <>
        <img className="auth-logo" src="/setho.jpeg" alt="SETHO" />
        <nav className="login-tabs" aria-label="Tipo de conta">
          <a href="#/entrar/voluntario" aria-current={perfil === "user" ? "page" : undefined}>
            <HandHeart size={16} aria-hidden="true" /> Voluntário
          </a>
          <a href="#/entrar/ong" aria-current={perfil === "ong" ? "page" : undefined}>
            <Building2 size={16} aria-hidden="true" /> ONG
          </a>
        </nav>
        {perfil === "ong"
          ? title("Entrar como ONG", "Acesse o painel da sua organização.")
          : perfil === "user"
            ? title("Entrar como voluntário", "Acompanhe suas doações e inscrições.")
            : title("Entrar na sua conta")}
        <Form
          key={route}
          submit="Entrar"
          busyText="Entrando…"
          fields={[
            field("email", "E-mail", "email"),
            field("password", "Senha", "password"),
          ]}
          beforeSubmit={
            <div className="login-options">
              <label>
                <Checkbox
                  checked={remember}
                  onCheckedChange={(v) => setRemember(v === true)}
                />
                Lembrar de mim
              </label>
              <a href="#/recuperar">Esqueci minha senha</a>
            </div>
          }
          onSubmit={async (v) => {
            const account = await repository.login(
              v.email,
              v.password,
              remember,
            );
            avisarPerfilDiferente(account, perfil);
            await finishLogin(account);
          }}
        />
        <div className="or-divider">
          <span>ou</span>
        </div>
        <GoogleButton onCredential={(credential) => enterWithGoogle(credential, perfil)} />
        {perfil === "ong" ? (
          link("cadastro-ong", "Cadastrar minha ONG", "secondary")
        ) : perfil === "user" ? (
          link("cadastro", "Criar conta de voluntário", "secondary")
        ) : (
          <>
            {link("cadastro", "Criar conta", "secondary")}
            {link("cadastro-ong", "Cadastrar minha ONG", "text-link")}
          </>
        )}
      </>
    );
  } else if ((page === "cadastro" || page === "cadastro-ong") && confirmacaoEmail) {
    body = (
      <>
        {title(
          "Confirme seu e-mail",
          "Falta só um passo para criar a conta.",
        )}
        <ConfirmarEmail
          key={confirmacaoEmail.email}
          pendente={confirmacaoEmail}
          onVoltar={() => setConfirmacaoEmail(null)}
        />
      </>
    );
  } else if (page === "cadastro" && googleSignup) {
    body = (
      <>
        {title(
          "Complete seu cadastro",
          `Você está entrando com o Google como ${googleSignup.email}. Falta só informar estes dados.`,
        )}
        <Form
          key={route + "-google"}
          submit="Concluir cadastro"
          verificar={["cpf"]}
          busyText="Criando sua conta…"
          initial={{ name: googleSignup.name }}
          fields={[
            field("name", "Nome", "nome"),
            field("cpf", "CPF", "cpf"),
            field("phone", "WhatsApp para contato", "tel"),
            field("cep", "CEP", "cep"),
            field("state", "Estado", "uf"),
            field("city", "Cidade"),
          ]}
          onSubmit={async (v) => {
            const account = await repository.registerUser(
              {
                name: v.name,
                city: v.city,
                state: v.state,
                cep: v.cep,
                phone: v.phone,
                cpf: v.cpf,
                googleCredential: googleSignup.credential,
              },
              remember,
            );
            setGoogleSignup(null);
            await finishLogin(account);
          }}
        />
        <p className="note">
          Ao criar a conta, você concorda com a{" "}
          <a href="/privacidade" target="_blank" rel="noopener noreferrer">
            Política de Privacidade
          </a>
          . Você entra pelo Google e pode criar uma senha do SETHO depois, em
          Perfil → Alterar senha.
        </p>
        {link("cadastro-ong", "Sou responsável por uma ONG", "secondary")}
        <button className="text-button" onClick={() => setGoogleSignup(null)}>
          Cancelar e usar e-mail e senha
        </button>
      </>
    );
  } else if (page === "cadastro") {
    body = (
      <>
        {title("Criar conta de usuário")}
        <GoogleButton text="signup_with" onCredential={enterWithGoogle} />
        <div className="or-divider">
          <span>ou preencha</span>
        </div>
        <Form
          key={route}
          submit="Criar conta"
          verificar={["cpf", "email"]}
          busyText="Criando sua conta…"
          fields={[
            field("name", "Nome", "nome"),
            field("cpf", "CPF", "cpf"),
            field("email", "E-mail", "email"),
            field("phone", "WhatsApp para contato", "tel"),
            field("cep", "CEP", "cep"),
            field("state", "Estado", "uf"),
            field("city", "Cidade"),
            field("password", "Senha", "password"),
            field("confirm", "Confirmar senha", "password"),
          ]}
          initial={rascunhoCadastro}
          onSubmit={async (v) => {
            const criarConta = async (codigo?: string, ticketAtual?: string) => {
              const account = await repository.registerUser(
                {
                  name: v.name,
                  email: v.email,
                  password: v.password,
                  city: v.city,
                  state: v.state,
                  cep: v.cep,
                  phone: v.phone,
                  cpf: v.cpf,
                  codigo,
                  ticket: ticketAtual,
                },
                remember,
              );
              setConfirmacaoEmail(null);
              setRascunhoCadastro({});
              await finishLogin(account);
            };
            // Antes de criar a conta, confirma o e-mail com um código
            // (a não ser que a confirmação esteja desligada no servidor).
            const pedido = await repository.pedirCodigoCadastro(v.email);
            if (pedido.dispensado) return criarConta();
            setRascunhoCadastro({ ...v, confirm: v.password });
            setConfirmacaoEmail({
              email: v.email.trim().toLowerCase(),
              ticket: pedido.ticket!,
              concluir: criarConta,
            });
          }}
        />
        <p className="note">
          Sua senha é guardada criptografada (hash) no servidor. Ao criar a
          conta, você concorda com a{" "}
          <a href="/privacidade" target="_blank" rel="noopener noreferrer">
            Política de Privacidade
          </a>
          .
        </p>
        {link("entrar", "Já tenho uma conta", "text-link")}
      </>
    );
  } else if (page === "recuperar") {
    body = (
      <>
        {title(
          "Recuperar acesso",
          "Informe o e-mail da sua conta. Vamos enviar um código para você criar uma nova senha.",
        )}
        <PasswordRecovery />
        {link("entrar", "Voltar para o login", "text-link")}
      </>
    );
  } else if (page === "tenho-ong") {
    body = (
      <>
        <span className="eyebrow">
          <Building2 size={18} /> PARA ORGANIZAÇÕES
        </span>
        {title(
          "Faça sua ONG fazer parte do SETHO",
          "Cadastre sua organização, apresente seu trabalho, receba doações e encontre pessoas dispostas a contribuir com sua causa.",
        )}
        <img className="auth-logo" src="/setho.jpeg" alt="SETHO" />
        {[
          "Receba doações",
          "Divulgue seus projetos",
          "Encontre voluntários",
          "Cadastre suas necessidades",
        ].map((t) => (
          <div className="step" key={t}>
            <Check size={20} />
            <b>{t}</b>
          </div>
        ))}
        {link("cadastro-ong", "Cadastrar minha ONG")}
        {link("entrar", "Minha ONG já está cadastrada", "text-link")}
      </>
    );
  } else if (page === "cadastro-ong") {
    const fields = [
      [
        field("name", "Nome da ONG", "nome-ong"),
        field("cnpj", "CNPJ", "cnpj"),
        { key: "category", label: "Área de atuação", options: categories },
        field("institutionEmail", "E-mail institucional", "email"),
        field("phone", "WhatsApp para contato", "tel"),
        field("pixKey", "Chave Pix para receber doações", "text", true),
      ],
      [
        field("cep", "CEP", "cep"),
        field("state", "Estado", "uf"),
        field("city", "Cidade"),
        field("district", "Bairro"),
        field("address", "Endereço"),
      ],
      [
        field("history", "História", "textarea"),
        field("description", "Descrição", "textarea"),
        field("mission", "Missão", "textarea"),
        field("mainNeeds", "Principais necessidades", "textarea"),
        field("image", "Logo/foto", "file", true),
      ],
      googleSignup
        ? [field("responsible", "Nome do responsável", "nome")]
        : [
            field("responsible", "Nome do responsável", "nome"),
            field("email", "E-mail", "email"),
            field("password", "Senha", "password"),
            field("confirm", "Confirmar senha", "password"),
          ],
    ];
    body = (
      <>
        {title("Cadastrar minha ONG")}
        <div className="between">
          <b>
            {
              [
                "Dados da organização",
                "Localização",
                "Sobre a organização",
                "Responsável",
              ][step - 1]
            }
          </b>
          <small>{step} de 4</small>
        </div>
        <Progress value={step * 25} className="fund-progress" />
        {step === 3 && (
          <div className="ai-banner">
            <Sparkles size={20} />
            <div>
              <b>A IA ajuda você a escrever</b>
              <p>
                Escreva com suas palavras e use <b>Melhorar com IA</b> para
                deixar a história, a descrição e a missão mais claras e
                atrativas, ou <b>Corrigir erros</b> para revisar a ortografia.
                Você decide se usa a sugestão.
              </p>
            </div>
          </div>
        )}
        {step === 4 && googleSignup && (
          <p className="note">
            A conta da ONG vai entrar com o Google ({googleSignup.email}).{" "}
            <button className="text-button" onClick={() => setGoogleSignup(null)}>
              Usar e-mail e senha
            </button>
          </p>
        )}
        <Form
          key={step + (googleSignup ? "-google" : "")}
          verificar={["cnpj", "email"]}
          fields={fields[step - 1]}
          initial={
            googleSignup && !draft.responsible
              ? { ...draft, responsible: googleSignup.name }
              : draft
          }
          below={
            step === 3
              ? (f, valor, alterar) =>
                  ["history", "description", "mission", "mainNeeds"].includes(
                    f.key,
                  ) && (
                    <FieldAssistant
                      campo={f.key}
                      texto={valor}
                      contexto={{
                        nome: draft.name,
                        causa: draft.category,
                        cidade: draft.city,
                        estado: draft.state,
                      }}
                      onUse={alterar}
                    />
                  )
              : undefined
          }
          submit={step === 4 ? "Cadastrar ONG" : "Continuar"}
          busyText={step === 4 ? "Cadastrando sua ONG…" : "Continuar"}
          onSubmit={async (v) => {
            const next = { ...draft, ...v };
            if (step === 1) await repository.checkCnpj(next.cnpj ?? "");
            const pixError = step === 1 ? erroNaChavePix(next.pixKey ?? "") : "";
            if (pixError) throw Error(pixError);
            setDraft(next);
            if (step < 4) {
              setStep(step + 1);
              window.scrollTo(0, 0);
              return;
            }
            const concluirOng = async (confirmacao?: { codigo: string; ticket: string }) => {
              await repository.registerOng(
                next as OngSignup,
                remember,
                googleSignup?.credential,
                confirmacao,
              );
              setGoogleSignup(null);
              setConfirmacaoEmail(null);
              await refresh();
              setStep(1);
              setDraft({});
              go("sucesso/ong");
            };
            // Pelo Google o e-mail já é confirmado; senão, pede o código.
            if (googleSignup) return concluirOng();
            const email = String(next.email ?? "");
            const pedido = await repository.pedirCodigoCadastro(email);
            if (pedido.dispensado) return concluirOng();
            setConfirmacaoEmail({
              email: email.trim().toLowerCase(),
              ticket: pedido.ticket!,
              concluir: (codigo, ticketAtual) => concluirOng({ codigo, ticket: ticketAtual }),
            });
          }}
        />
        {step === 4 && (
          <p className="note">
            Ao cadastrar a ONG, você concorda com a{" "}
            <a href="/privacidade" target="_blank" rel="noopener noreferrer">
              Política de Privacidade
            </a>
            . Os dados da organização ficam públicos na página da ONG.
          </p>
        )}
        {step > 1 && (
          <button className="text-button" onClick={() => setStep(step - 1)}>
            Voltar à etapa anterior
          </button>
        )}
      </>
    );
  } else if (
    !user &&
    [
      "inicio",
      "doacoes",
      "meus-voluntariados",
      "perfil",
      "editar-perfil",
      "senha",
      "painel",
      "minha-ong",
      "gerenciar",
      "novo",
      "editar",
      "editar-ong",
      "notificacoes",
      "recebidas",
      "inscritos",
      "excluir-conta",
    ].includes(page)
  ) {
    body = (
      <div className="success">
        <UserRound size={44} />
        {title(
          "Faça parte dessa comunidade.",
          "Entre para acompanhar suas doações, inscrições e sua organização.",
        )}
        {link("entrar", "Entrar")}
        {link("cadastro", "Criar conta", "secondary")}
      </div>
    );
  } else if (page === "excluir-conta") {
    body = (
      <>
        {title(
          "Excluir minha conta",
          "Você pode excluir a sua conta quando quiser. Isso não pode ser desfeito.",
        )}
        <section className="card danger-card">
          <h2>O que acontece</h2>
          {admin ? (
            <ul>
              <li>
                A ONG <b>{own?.name}</b> sai do catálogo, e as vagas,
                necessidades e projetos dela são encerrados.
              </li>
              <li>
                Os dados de contato (WhatsApp, endereço, CEP, chave Pix, CNPJ),
                os textos e as imagens da ONG são apagados.
              </li>
              <li>
                Os seus dados de responsável (nome, e-mail, telefone) são
                apagados. Você não consegue mais entrar com esta conta.
              </li>
              <li>
                As doações já recebidas continuam no histórico de quem doou,
                só com o nome da ONG.
              </li>
            </ul>
          ) : (
            <ul>
              <li>
                A sua conta e os seus dados (nome, e-mail, CPF, WhatsApp,
                endereço e foto) são apagados.
              </li>
              <li>
                As suas inscrições em vagas, ONGs favoritas e notificações
                também são apagadas.
              </li>
              <li>
                As doações que você fez continuam contando para as ONGs, mas
                sem o seu nome.
              </li>
              <li>Você não consegue mais entrar com esta conta.</li>
            </ul>
          )}
          <p className="note">
            Se mudar de ideia depois, é possível criar uma conta nova com o
            mesmo e-mail{admin ? " e o mesmo CNPJ" : " e o mesmo CPF"}.
          </p>
        </section>
        {user!.hasPassword === false ? (
          <>
            <p className="note">
              Para confirmar, entre de novo com a sua conta Google.
            </p>
            <GoogleButton
              text="continue_with"
              onCredential={(credential) => deleteMyAccount("", credential)}
            />
          </>
        ) : (
          <Form
            key={route}
            submit="Excluir minha conta"
            busyText="Excluindo…"
            fields={[field("password", "Digite a sua senha para confirmar", "password")]}
            onSubmit={(v) => deleteMyAccount(v.password)}
          />
        )}
        {link("perfil", "Cancelar e voltar ao perfil", "text-link")}
      </>
    );
  } else if (page === "apoiar") {
    body = <SupporterPage key={user?.id ?? "anon"} user={user} onChange={() => void refresh()} />;
  } else if (page === "admin") {
    body = user!.isAdmin ? (
      <AdminPanel />
    ) : (
      <>
        {title(
          "Área restrita",
          "Esta área é só para a equipe que mantém o SETHO.",
        )}
        {link("perfil", "Voltar ao perfil")}
      </>
    );
  } else if (page === "inicio") {
    body = (
      <>
        <section className="user-welcome">
          <h1>
            Olá, {user!.name.split(" ")[0]}! <span>👋</span>
          </h1>
          <p>Como você quer ajudar hoje?</p>
          <div className="quick-help">
            {(
              [
                [MapPin, "Encontrar uma ONG", "ongs"],
                [HandHeart, "Quero voluntariar", "voluntariado"],
                [Heart, "Fazer uma doação", "ongs"],
              ] satisfies IconLink[]
            ).map(([Icon, t, p]) => (
              <a href={"#/" + p} key={t}>
                <span>
                  <Icon
                    size={25}
                    fill={t === "Fazer uma doação" ? "currentColor" : "none"}
                  />
                </span>
                <b>{t}</b>
              </a>
            ))}
          </div>
        </section>
        <section>
          <h2>Seu impacto</h2>
          <ImpactStrip
            items={[
              [
                money(mineConfirmed.reduce((a, d) => a + d.amount, 0)),
                "Total doado",
              ],
              [
                new Set(mineConfirmed.map((d) => d.org)).size,
                "ONGs apoiadas",
              ],
              [mineReg.length, "Voluntariados"],
            ]}
          />
        </section>
        <section>
          <div className="section-heading">
            <h2>ONGs em destaque</h2>
            <a href="#/ongs">
              Ver todas <ChevronRight size={14} />
            </a>
          </div>
          {cards(
            [...db.orgs]
              .sort(
                (a, b) =>
                  Number(b.state === user!.state) -
                  Number(a.state === user!.state),
              )
              .slice(0, 2),
            true,
          )}
        </section>
        <section>
          <div className="section-heading">
            <h2>Seu tempo faz a diferença</h2>
            <a href="#/voluntariado">Ver todas</a>
          </div>
          {opportunities(db.opportunities.slice(0, 1))}
        </section>
      </>
    );
  } else if (page === "doacoes") {
    body = (
      <>
        {title("Minhas doações")}
        <ImpactStrip
          items={[
            [
              money(mineConfirmed.reduce((a, d) => a + d.amount, 0)),
              "Total doado",
            ],
            [mineConfirmed.length, "Doações confirmadas"],
            [new Set(mineConfirmed.map((d) => d.org)).size, "ONGs apoiadas"],
          ]}
        />
        <h2>Histórico de doações</h2>
        {history(mineDon)}
        {link("ongs", "Fazer uma doação")}
      </>
    );
  } else if (page === "meus-voluntariados") {
    const list = mineReg.filter(
      (r) => activityStatus === "all" || r.status === activityStatus,
    );
    body = (
      <>
        {title("Meus voluntariados")}
        <FilterChips
          label="Status do voluntariado"
          value={activityStatus}
          onChange={setActivityStatus}
          items={[
            { value: "all", label: "Todos" },
            { value: "Inscrito", label: "Inscritos" },
            { value: "Concluído", label: "Concluídos" },
            { value: "Encerrado", label: "Encerrados" },
          ]}
        />
        {list.length
          ? list.map((r) => {
              const v = db.opportunities.find(
                (v) => v.id === r.opportunity,
              );
              return v ? (
                <OpportunityCard
                  key={r.id}
                  item={v}
                  org={db.orgs.find((o) => o.id === r.org)}
                  registration={r}
                />
              ) : null;
            })
          : empty(
              activityStatus === "all"
                ? "Seu próximo gesto começa aqui"
                : "Nenhum voluntariado neste status",
            )}
        {link("voluntariado", "Encontrar voluntariado")}
      </>
    );
  } else if (page === "perfil") {
    const rows: IconLink[] = admin
      ? [
          [UserRound, "Editar perfil", "editar-perfil"],
          [LockKeyhole, "Alterar senha", "senha"],
          [Building2, "Minha ONG", "minha-ong"],
          [Heart, "Doações recebidas", "recebidas"],
          [Users, "Voluntários inscritos", "inscritos"],
          [Bell, "Notificações", "notificacoes"],
        ]
      : [
          [UserRound, "Editar perfil", "editar-perfil"],
          [LockKeyhole, "Alterar senha", "senha"],
          [Bell, "Notificações", "notificacoes"],
          [Heart, "Minhas doações", "doacoes"],
          [Sprout, "Meus voluntariados", "meus-voluntariados"],
          [Building2, "ONGs apoiadas", "apoiadas"],
        ];
    // A equipe SETHO não vê o convite para apoiar: ela já tem os selos.
    if (!user!.supporter && !user!.isAdmin)
      rows.push([BadgeCheck, "Seja Apoiador SETHO", "apoiar"]);
    if (user!.isAdmin)
      rows.push([ShieldCheck, "Área da equipe SETHO", "admin"]);
    body = (
      <>
        {title("Meu perfil")}
        <div className="profile">
          <div className="avatar">
            {user!.photo ? (
              <img src={user!.photo} alt={user!.name} />
            ) : (
              <UserRound size={46} />
            )}
            <a
              className="avatar-edit"
              href="#/editar-perfil"
              aria-label="Alterar foto"
            >
              <Camera size={16} />
            </a>
          </div>
          <h2>{user!.name}</h2>
          <div className="profile-badges">
            <SupporterBadge on={user!.supporter || user!.isAdmin} />
            <TeamBadge on={user!.isAdmin} />
          </div>
          <p>
            {user!.email}
            <br />
            {user!.city}
            {user!.cpfMascarado && (
              <>
                <br />
                CPF {user!.cpfMascarado}
              </>
            )}
          </p>
        </div>
        <div className="profile-menu">
          {rows.map(([Icon, t, p]) => (
            <a className="menu-link" href={"#/" + p} key={p}>
              <Icon size={20} />
              <span>{t}</span>
              <ChevronRight size={16} />
            </a>
          ))}
          <label className="menu-link notification-preference">
            <Bell size={20} />
            <span>Receber notificações</span>
            <Switch
              checked={user!.notifications !== false}
              onCheckedChange={(v) => {
                void run(() => repository.updateProfile({ notifications: v }));
              }}
            />
          </label>
          <button
            className="menu-link logout-row"
            onClick={async () => {
              repository.logout();
              await refresh();
              go("");
            }}
          >
            <LogOut size={20} />
            <span>Sair</span>
          </button>
        </div>
        <a className="danger-link" href="#/excluir-conta">
          <Trash2 size={16} />
          Excluir minha conta
        </a>
      </>
    );
  } else if (page === "editar-perfil" || page === "senha") {
    body = (
      <>
        {title(
          page !== "senha"
            ? "Editar perfil"
            : user!.hasPassword === false
              ? "Criar senha"
              : "Alterar senha",
        )}
        <Form
          key={route}
          initial={page === "senha" ? {} : user!}
          fields={
            page === "senha"
              ? [
                  field("password", "Nova senha", "password"),
                  field("confirm", "Confirmar senha", "password"),
                ]
              : [
                  field("name", "Nome", "nome"),
                  field("email", "E-mail", "email"),
                  field("phone", "WhatsApp para contato", "tel"),
                  field("cep", "CEP", "cep"),
                  field("state", "Estado", "uf"),
                  field("city", "Cidade"),
                  field("photo", "Foto", "file", true),
                ]
          }
          onSubmit={async (v) => {
            if (page === "senha") await repository.changePassword(v.password);
            else
              await repository.updateProfile({
                name: v.name,
                email: v.email,
                city: v.city,
                state: v.state,
                cep: v.cep,
                phone: v.phone,
                photo: v.photo,
              });
            await refresh();
            toast.success(
              page === "senha" ? "Senha atualizada" : "Perfil atualizado",
            );
            go("perfil");
          }}
        />
      </>
    );
  } else if (page === "apoiadas" || page === "favoritas") {
    body = (
      <>
        {title(page === "apoiadas" ? "ONGs apoiadas" : "ONGs favoritas")}
        {cards(
          db.orgs.filter((o) =>
            page === "favoritas"
              ? db.favorites.includes(o.id)
              : mineConfirmed.some((d) => d.org === o.id),
          ),
        )}
      </>
    );
  } else if (page === "notificacoes") {
    const ns = db.notifications.filter(
      (n) =>
        (n.owner === user!.id || n.owner === user!.org) &&
        (noticeType === "all" ||
          (noticeType === "donation"
            ? /doaç/i.test(n.text)
            : /volunt|inscri|oportunidade/i.test(n.text))),
    );
    body = (
      <>
        {title("Notificações")}
        <FilterChips
          label="Tipo de notificação"
          value={noticeType}
          onChange={setNoticeType}
          items={[
            { value: "all", label: "Todas" },
            { value: "donation", label: "Doações" },
            { value: "volunteer", label: "Voluntariado" },
          ]}
        />
        {ns.length ? (
          <>
            <button
              className="mark-read"
              onClick={() => {
                void run(() => repository.markNotificationsRead());
              }}
            >
              Marcar todas como lidas
            </button>
            {ns.map((n) => (
              <NoticeCard key={n.id} notice={n} />
            ))}
          </>
        ) : (
          empty("Tudo em dia por aqui")
        )}
      </>
    );
  } else if (
    [
      "painel",
      "minha-ong",
      "editar-ong",
      "gerenciar",
      "novo",
      "editar",
      "inscritos",
      "recebidas",
      "assistente",
    ].includes(page) &&
    !admin
  ) {
    body = (
      <>
        {title(
          "Área da organização",
          "Entre com uma conta de ONG para administrar seus projetos.",
        )}
        {link("entrar", "Entrar como ONG")}
      </>
    );
  } else if (
    [
      "painel",
      "minha-ong",
      "editar-ong",
      "gerenciar",
      "novo",
      "editar",
      "inscritos",
      "recebidas",
      "assistente",
    ].includes(page) &&
    !own
  ) {
    body = (
      <>
        {title(
          "Organização não encontrada",
          "Não conseguimos carregar os dados da sua ONG. Saia e entre de novo; se continuar, fale com a equipe SETHO.",
        )}
        {link("perfil", "Ir para o perfil")}
      </>
    );
  } else if (page === "painel") {
    const ds = db.donations.filter((d) => d.org === own!.id),
      confirmed = ds.filter(isConfirmed),
      pending = ds.filter((d) => d.status === "pendente").length,
      rs = db.registrations.filter((r) => r.org === own!.id);
    body = (
      <>
        <span className="eyebrow">PAINEL DA ONG</span>
        {title(
          "Olá, " + own!.name + "!",
          "Cada conexão faz sua causa ir mais longe.",
        )}
        {pending > 0 && (
          <a className="pending-donations" href="#/recebidas">
            <Heart size={18} />
            <span>
              <b>
                {pending === 1
                  ? "1 doação por Pix aguardando você"
                  : pending + " doações por Pix aguardando você"}
              </b>
              Confira no extrato do banco e confirme o que chegou.
            </span>
            <ChevronRight size={16} />
          </a>
        )}
        {stats([
          [
            money(confirmed.reduce((a, d) => a + d.amount, 0)),
            "Total recebido",
          ],
          [confirmed.length, "Doações"],
          [db.projects.filter((p) => p.org === own!.id).length, "Projetos"],
          [
            db.needs.filter((p) => p.org === own!.id).length,
            "Necessidades",
          ],
          [rs.length, "Voluntários"],
        ])}
        <h2>Ações rápidas</h2>
        {[
          ["needs", "Nova necessidade"],
          ["projects", "Novo projeto"],
          ["opportunities", "Nova oportunidade de voluntariado"],
        ].map(([p, t]) => (
          <Fragment key={p}>
            {link(
              "novo/" + p,
              <>
                <Plus size={18} />
                {t}
              </>,
              "secondary",
            )}
          </Fragment>
        ))}
        {link(
          "assistente",
          <>
            <Sparkles size={18} />
            Assistente de escrita com IA
          </>,
        )}
        {link("editar-ong", "Editar ONG", "text-link")}
        <h2>Últimas doações</h2>
        {history(ds.slice(0, 3))}
        <h2>Últimos voluntários</h2>
        {rs.length
          ? rs.slice(0, 3).map((r) => (
              <div className="card" key={r.id}>
                {r.name} · {r.status}
              </div>
            ))
          : empty("Aguardando novos voluntários")}
        <h2>Projetos ativos</h2>
        {funding(
          db.projects.filter((p) => p.org === own!.id),
          "projects",
        )}
      </>
    );
  } else if (page === "minha-ong") {
    body = (
      <>
        {title("Minha ONG")}
        <img className="auth-logo" src={own!.image} alt={own!.name} />
        <h2>{own!.name}</h2>
        <span className="tag">{own!.category}</span>
        <p>
          {own!.city} · {own!.district}
        </p>
        <h3>História</h3>
        <p>{own!.history}</p>
        <h3>Descrição</h3>
        <p>{own!.description}</p>
        <h3>Missão</h3>
        <p>{own!.mission}</p>
        {link("editar-ong", "Editar informações")}
        {link("ong/" + own!.id, "Ver página pública", "secondary")}
      </>
    );
  } else if (page === "editar-ong") {
    body = (
      <>
        {title("Editar minha ONG")}
        <div className="ai-banner">
          <Sparkles size={20} />
          <div>
            <b>A IA ajuda você a escrever</b>
            <p>
              Nos campos <b>História</b>, <b>Descrição</b>, <b>Missão</b> e{" "}
              <b>Principais necessidades</b>, use <b>Melhorar com IA</b> para
              deixar o texto mais claro e atrativo, ou <b>Corrigir erros</b>{" "}
              para revisar a ortografia. A IA usa o nome, a causa e a cidade da
              sua ONG. Você decide se usa a sugestão, e nada muda até clicar em{" "}
              <b>Salvar</b>.
            </p>
          </div>
        </div>
        <Form
          key={route}
          initial={own}
          below={(f, valor, alterar) =>
            ["history", "description", "mission", "mainNeeds"].includes(
              f.key,
            ) && <FieldAssistant campo={f.key} texto={valor} onUse={alterar} />
          }
          fields={[
            field("name", "Nome da ONG", "nome-ong"),
            field("phone", "WhatsApp para contato", "tel"),
            field("pixKey", "Chave Pix para receber doações", "text", true),
            field("cep", "CEP", "cep"),
            field("state", "Estado", "uf"),
            field("city", "Cidade"),
            field("district", "Bairro"),
            field("address", "Endereço", "text", true),
            { key: "category", label: "Categoria", options: categories },
            field("history", "História", "textarea"),
            field("description", "Descrição", "textarea"),
            field("mission", "Missão", "textarea"),
            field("mainNeeds", "Principais necessidades", "textarea", true),
            field("image", "Logo", "file", true),
            field("cover", "Capa", "file", true),
          ]}
          onSubmit={async (v) => {
            const pixError = erroNaChavePix(v.pixKey ?? "");
            if (pixError) throw Error(pixError);
            await repository.updateOng(v);
            await refresh();
            toast.success("Informações atualizadas");
            go("minha-ong");
          }}
        />
      </>
    );
  } else if (page === "gerenciar") {
    const type = itemTypes.find((t) => t === id) ?? "needs";
    const names: Record<ItemType, string> = {
      needs: "Necessidades",
      projects: "Projetos",
      opportunities: "Oportunidades",
    };
    body = (
      <>
        {title(names[type])}
        {link(
          "novo/" + type,
          <>
            <Plus size={18} />
            Cadastrar{" "}
            {type === "projects"
              ? "projeto"
              : type === "needs"
                ? "necessidade"
                : "oportunidade"}
          </>,
        )}
        {type === "opportunities" ? (
          <>
            {opportunities(
              db.opportunities.filter((v) => v.org === own!.id),
            )}
            {link("inscritos", "Ver voluntários inscritos", "secondary")}
          </>
        ) : (
          funding(
            db[type].filter((v) => v.org === own!.id),
            type,
          )
        )}
      </>
    );
  } else if (page === "novo" || page === "editar") {
    const type = itemTypes.find((t) => t === id) ?? "needs",
      vol = type === "opportunities",
      editing = page === "editar",
      items: (FundingItem | Opportunity)[] = db[type],
      record = editing
        ? items.find((n) => n.id === arg && n.org === own!.id)
        : undefined;
    const fields = vol
      ? [
          field("title", "Título"),
          field("description", "Descrição", "textarea"),
          { key: "category", label: "Categoria", options: categories },
          field("date", "Data de início", "date"),
          field("endDate", "Data de término (estimada)", "date"),
          field("time", "Horário", "time"),
          field("location", "Local"),
          field("slots", "Quantidade de vagas", "vagas"),
          field("requirements", "Requisitos", "textarea"),
        ]
      : [
          field("title", type === "projects" ? "Nome do projeto" : "Título"),
          field("description", "Descrição", "textarea"),
          ...(type === "projects"
            ? [
                field("objective", "Objetivo", "textarea"),
                field("audience", "Público beneficiado"),
              ]
            : [{ key: "category", label: "Categoria", options: categories }]),
          field("goal", "Valor necessário (R$)", "valor"),
          field("image", "Imagem", "file", true),
          field("deadline", "Prazo", "date"),
        ];
    body =
      editing && !record ? (
        empty("Cadastro não encontrado nesta ONG")
      ) : (
        <>
          {title(
            editing
              ? type === "projects"
                ? "Editar projeto"
                : "Editar necessidade"
              : vol
                ? "Nova oportunidade"
                : type === "projects"
                  ? "Novo projeto"
                  : "Nova necessidade",
          )}
          <Form
            key={route}
            initial={record || {}}
            fields={fields}
            below={
              vol
                ? (f, valor, alterar) =>
                    f.key === "description" || f.key === "requirements" ? (
                      <FieldAssistant
                        campo={f.key === "description" ? "vagaDescricao" : "vagaRequisitos"}
                        texto={valor}
                        onUse={alterar}
                      />
                    ) : null
                : undefined
            }
            submit={
              editing
                ? "Salvar alterações"
                : vol
                  ? "Publicar oportunidade"
                  : type === "projects"
                    ? "Publicar projeto"
                    : "Publicar necessidade"
            }
            onSubmit={async (v) => {
              if (
                !/^\d{4}-\d{2}-\d{2}$/.test(v.date || v.deadline) ||
                !Number.isFinite(Date.parse(v.date || v.deadline)) ||
                (v.date || v.deadline) < new Date().toISOString().slice(0, 10)
              )
                throw Error("Escolha uma data futura.");
              if (v.endDate && v.endDate < v.date)
                throw Error("A data de término não pode ser antes da data de início.");
              await repository.saveItem(
                type,
                v,
                editing ? arg : undefined,
              );
              await refresh();
              toast.success(
                editing ? "Alterações salvas" : "Publicado com sucesso",
              );
              go("gerenciar/" + type);
            }}
          />
        </>
      );
  } else if (page === "inscritos") {
    const rs = db.registrations.filter((r) => r.org === own!.id);
    body = (
      <>
        {title("Voluntários inscritos")}
        {rs.length
          ? rs.map((r) => (
              <div className="card" key={r.id}>
                <h2>{r.name}</h2>
                <SupporterBadge on={r.supporter} />
                {linkWhatsApp(r.phone) && (
                  <a
                    className="text-link whatsapp-link"
                    href={
                      linkWhatsApp(
                        r.phone,
                        "Olá, " +
                          r.name +
                          "! Aqui é da " +
                          own!.name +
                          ", sobre sua inscrição no SETHO.",
                      )!
                    }
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <MessageCircle size={16} />
                    {formatarTelefone(r.phone)}
                  </a>
                )}
                <p>
                  {
                    db.opportunities.find((v) => v.id === r.opportunity)
                      ?.title
                  }
                </p>
                <small>Inscrição em {r.date}</small>
                <Choice
                  label="Status"
                  value={r.status}
                  options={["Inscrito", "Concluído", "Encerrado"]}
                  onChange={(v: string) => {
                    void run(
                      () => repository.updateRegistration(r.id, v),
                      "Status atualizado",
                    );
                  }}
                />
              </div>
            ))
          : empty("Nenhum voluntário inscrito")}
      </>
    );
  } else if (page === "recebidas") {
    const all = db.donations.filter((d) => d.org === own!.id),
      ds = all.filter(isConfirmed),
      pending = all.filter((d) => d.status === "pendente");
    body = (
      <>
        {title("Doações recebidas")}
        {pending.length > 0 && (
          <section className="pending-section">
            <h2>Aguardando confirmação</h2>
            <p className="note">
              Procure cada Pix no extrato do banco da ONG, pelo nome e pelo
              valor. Só as doações confirmadas contam na meta e nos totais.
            </p>
            <div className="responsive-card-grid">
              {pending.map((d) => (
                <div className="card pending-card" key={d.id}>
                  <div className="between">
                    <b>{d.donorName || "Doador"}</b>
                    <b>{money(d.amount)}</b>
                  </div>
                  <p>{d.targetTitle || "Apoio à organização"}</p>
                  <small>Pix informado em {d.date}</small>
                  <div className="donation-actions">
                    <button
                      className="primary"
                      onClick={() => {
                        void run(
                          () => repository.reviewDonation(d.id, "confirmada"),
                          "Doação confirmada. O valor já conta na meta.",
                        );
                      }}
                    >
                      <Check size={16} />
                      Recebi
                    </button>
                    <button
                      className="secondary"
                      onClick={() => {
                        if (
                          !window.confirm(
                            "Marcar como não recebida? Quem doou será avisado para falar com a ONG. Isso não pode ser desfeito.",
                          )
                        )
                          return;
                        void run(
                          () => repository.reviewDonation(d.id, "nao_recebida"),
                          "Doação marcada como não recebida.",
                        );
                      }}
                    >
                      Não recebi
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
        {stats([
          [
            money(ds.reduce((a, d) => a + d.amount, 0)),
            "Total recebido",
          ],
          [ds.length, "Doações"],
          [
            new Set(
              ds
                .filter((d) =>
                  db.needs.some((n) => n.id === d.target),
                )
                .map((d) => d.target),
            ).size,
            "Necessidades apoiadas",
          ],
          [
            new Set(
              ds
                .filter((d) =>
                  db.projects.some((n) => n.id === d.target),
                )
                .map((d) => d.target),
            ).size,
            "Projetos apoiados",
          ],
        ])}
        <h2>Histórico</h2>
        {history(all)}
      </>
    );
  } else if (page === "assistente") {
    const kind = (["needs", "projects"] as const).find((t) => t === id);
    const item = kind
      ? db[kind].find((n) => n.id === arg && n.org === own!.id)
      : undefined;
    const brief = item
      ? [
          item.title,
          item.description,
          item.objective,
          "Meta: " +
            money(Number(item.goal)) +
            " (já arrecadado " +
            money(Number(item.raised)) +
            ")",
          item.deadline && "Prazo: " + date(item.deadline),
          "Como ajudar: doação pelo app SETHO",
        ]
          .filter(Boolean)
          .join("\n")
      : "";
    body = (
      <>
        {title(
          "Assistente de escrita",
          "A IA ajuda sua ONG a criar divulgações e revisar textos, sem precisar de uma agência.",
        )}
        <WritingAssistant key={route} initialText={brief} />
      </>
    );
  } else {
    body = (
      <>
        {title("Página não encontrada")}
        {link("", "Voltar ao início")}
      </>
    );
  }
  return (
    <AppShell
      user={user}
      admin={admin}
      ready={ready}
      route={route}
      notifications={db.notifications}
    >
      {body}
    </AppShell>
  );
}
