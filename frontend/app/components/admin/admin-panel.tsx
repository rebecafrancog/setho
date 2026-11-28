"use client";
/**
 * Área da equipe SETHO (#/admin): só para contas com isAdmin.
 *
 * 1. Pedidos de selo: a equipe confere no painel da campanha do Apoia.se se
 *    o e-mail informado aparece entre os apoiadores e aprova ou recusa.
 * 2. Busca de contas: dá ou tira o selo de qualquer conta (usuário ou ONG),
 *    sem precisar do comando no terminal.
 * A API confere de novo se a conta é da equipe (o botão escondido não basta).
 */
import { useCallback, useEffect, useState } from "react";
import { BadgeCheck, Check, Search, X } from "lucide-react";
import { toast } from "sonner";
import {
  repository,
  type AdminAccount,
  type SupporterRequestInfo,
} from "../../services/repository";
import { errorMessage } from "../../utils/errors";
import { SupporterBadge } from "../../user-ui";
import { empty, title } from "../common/page-elements";

const tipo = (role: string) => (role === "ong" ? "ONG" : "Voluntário");

export function AdminPanel() {
  const [pedidos, setPedidos] = useState<SupporterRequestInfo[] | null>(null);
  const [busca, setBusca] = useState("");
  const [contas, setContas] = useState<AdminAccount[] | null>(null);
  const [ocupado, setOcupado] = useState("");

  const carregarPedidos = useCallback(async () => {
    try {
      setPedidos(await repository.adminRequests());
    } catch (e) {
      toast.error(errorMessage(e, "Não foi possível carregar os pedidos."));
      setPedidos([]);
    }
  }, []);

  // Primeira carga: o resultado só é usado se a tela ainda estiver aberta.
  useEffect(() => {
    let ativo = true;
    repository
      .adminRequests()
      .then((lista) => ativo && setPedidos(lista))
      .catch((e) => {
        if (!ativo) return;
        toast.error(errorMessage(e, "Não foi possível carregar os pedidos."));
        setPedidos([]);
      });
    return () => {
      ativo = false;
    };
  }, []);

  async function revisar(p: SupporterRequestInfo, status: "aprovado" | "recusado") {
    if (
      status === "recusado" &&
      !window.confirm(
        `Recusar o pedido de ${p.account?.name}? A pessoa será avisada para conferir o e-mail.`,
      )
    )
      return;
    setOcupado("pedido-" + p.id);
    try {
      await repository.reviewSupporterRequest(p.id, status);
      toast.success(status === "aprovado" ? "Selo concedido." : "Pedido recusado.");
      await carregarPedidos();
    } catch (e) {
      toast.error(errorMessage(e, "Não foi possível concluir."));
    } finally {
      setOcupado("");
    }
  }

  async function buscar() {
    setOcupado("busca");
    try {
      setContas(await repository.adminSearchAccounts(busca));
    } catch (e) {
      toast.error(errorMessage(e, "Não foi possível buscar."));
    } finally {
      setOcupado("");
    }
  }

  async function mudarSelo(conta: AdminAccount) {
    const dar = !conta.supporter;
    if (!dar && !window.confirm(`Tirar o selo de ${conta.name}?`)) return;
    setOcupado("conta-" + conta.id);
    try {
      await repository.adminSetSupporter(conta.id, dar);
      toast.success(dar ? "Selo concedido." : "Selo removido.");
      setContas((lista) =>
        (lista ?? []).map((c) => (c.id === conta.id ? { ...c, supporter: dar } : c)),
      );
      await carregarPedidos();
    } catch (e) {
      toast.error(errorMessage(e, "Não foi possível concluir."));
    } finally {
      setOcupado("");
    }
  }

  return (
    <>
      {title(
        "Área da equipe SETHO",
        "Aprove os pedidos do selo Apoiador SETHO e dê ou tire o selo de qualquer conta.",
      )}

      <h2>Pedidos de selo</h2>
      <p className="note">
        Antes de aprovar, confira no painel da campanha do Apoia.se se o e-mail
        informado aparece entre os apoiadores.
      </p>
      {pedidos === null ? (
        <p className="note">Carregando…</p>
      ) : pedidos.length === 0 ? (
        empty("Nenhum pedido esperando")
      ) : (
        <div className="responsive-card-grid">
          {pedidos.map((p) => (
            <div className="card" key={p.id}>
              <div className="between">
                <b>{p.account?.name}</b>
                <span className="tag">{tipo(p.account?.role ?? "")}</span>
              </div>
              <p>
                Login: {p.account?.email}
                <br />
                E-mail no Apoia.se: <b>{p.apoiaEmail}</b>
              </p>
              <small>Pedido em {p.date}</small>
              <div className="donation-actions">
                <button
                  className="primary"
                  disabled={!!ocupado}
                  onClick={() => void revisar(p, "aprovado")}
                >
                  <Check size={16} />
                  Aprovar
                </button>
                <button
                  className="secondary"
                  disabled={!!ocupado}
                  onClick={() => void revisar(p, "recusado")}
                >
                  <X size={16} />
                  Recusar
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <h2>Dar ou tirar o selo</h2>
      <form
        className="admin-search"
        onSubmit={(e) => {
          e.preventDefault();
          void buscar();
        }}
      >
        <label className="search">
          <Search size={18} />
          <input
            aria-label="Buscar conta"
            placeholder="E-mail, nome da pessoa ou da ONG"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
          />
        </label>
        <button className="secondary" disabled={busca.trim().length < 3 || !!ocupado}>
          Buscar
        </button>
      </form>
      {contas !== null &&
        (contas.length === 0 ? (
          empty("Nenhuma conta encontrada")
        ) : (
          <div className="responsive-card-grid">
            {contas.map((c) => (
              <div className="card" key={c.id}>
                <div className="between">
                  <b>{c.name}</b>
                  <span className="tag">{tipo(c.role)}</span>
                </div>
                <p>{c.email}</p>
                <SupporterBadge on={c.supporter} />
                <button
                  className={c.supporter ? "secondary" : "primary"}
                  disabled={!!ocupado}
                  onClick={() => void mudarSelo(c)}
                >
                  <BadgeCheck size={16} />
                  {c.supporter ? "Tirar o selo" : "Dar o selo"}
                </button>
              </div>
            ))}
          </div>
        ))}
    </>
  );
}
