"use client";
import {
  BadgeCheck,
  Heart,
  MapPin,
  CalendarDays,
  HandHeart,
  ChevronRight,
  Leaf,
  ShieldCheck,
} from "lucide-react";
import type { ReactNode } from "react";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { donationStatusLabel } from "./modelos/setho";
import type {
  Donation,
  Notification,
  Opportunity,
  Organization,
  Registration,
} from "./modelos/setho";
export const donationCode = "SETHO-DEMONSTRACAO-SEM-VALOR-DE-PAGAMENTO";
export const cityOf = (org: Pick<Organization, "city" | "state">) =>
  org.city + (org.state ? "/" + org.state : "");
/** "15/12/2026" ou, com término diferente, "15/12/2026 a 20/12/2026". */
export const periodoDaVaga = (vaga: Pick<Opportunity, "date" | "endDate">) => {
  const dia = (d: string) => new Date(d + "T12:00:00").toLocaleDateString("pt-BR");
  return vaga.endDate && vaga.endDate !== vaga.date
    ? `${dia(vaga.date)} a ${dia(vaga.endDate)}`
    : dia(vaga.date);
};
/** "Mangabeira · João Pessoa/PB" (o bairro só aparece se existir). */
const placeOf = (org: Organization) =>
  (org.district ? org.district + " · " : "") + cityOf(org);
export function CauseBadge({ children }: { children: ReactNode }) {
  return <span className="cause-badge">{children}</span>;
}
export function SupporterBadge({ on }: { on?: boolean }) {
  return on ? (
    <span
      className="supporter-badge"
      title="Apoia a manutenção da plataforma SETHO"
    >
      <BadgeCheck size={13} aria-hidden="true" />
      Apoiador SETHO
    </span>
  ) : null;
}
/** Selo da equipe que administra o SETHO (aparece no perfil das contas admin). */
export function TeamBadge({ on }: { on?: boolean }) {
  return on ? (
    <span className="team-badge" title="Faz parte da equipe que administra o SETHO">
      <ShieldCheck size={13} aria-hidden="true" />
      Admin SETHO
    </span>
  ) : null;
}
export function OrganizationIdentity({
  org,
  small = false,
}: {
  org: Organization;
  small?: boolean;
}) {
  return (
    <div className={"organization-identity " + (small ? "small" : "")}>
      <img src={org.image || "/setho.jpeg"} alt="" />
      <div>
        <h3>{org.name}</h3>
        <p>
          <MapPin size={12} />
          {placeOf(org)}
        </p>
        <div className="badge-row">
          <CauseBadge>{org.category}</CauseBadge>
          <SupporterBadge on={org.supporter} />
        </div>
      </div>
    </div>
  );
}
export function OrganizationCard({
  org,
  favorite,
  onFavorite,
  compact = false,
}: {
  org: Organization;
  favorite: boolean;
  onFavorite: () => void;
  compact?: boolean;
}) {
  return (
    <article className={"organization-card " + (compact ? "compact" : "")}>
      <div className="organization-top">
        <div className="organization-thumb">
          <img src={org.cover || "/community.jpg"} alt="" />
          <img className="thumb-mark" src={org.image || "/setho.jpeg"} alt="" />
        </div>
        <div className="organization-caption">
          <h3>{org.name}</h3>
          <p>
            <MapPin size={12} />
            {placeOf(org)}
          </p>
          <div className="badge-row">
            <CauseBadge>{org.category}</CauseBadge>
            <SupporterBadge on={org.supporter} />
          </div>
        </div>
        {!compact && (
          <button
            className="favorite-button"
            aria-label={
              favorite ? "Remover ONG dos favoritos" : "Favoritar ONG"
            }
            aria-pressed={favorite}
            onClick={onFavorite}
          >
            <Heart size={17} fill={favorite ? "currentColor" : "none"} />
          </button>
        )}
      </div>
      {!compact && <p className="org-description">{org.description}</p>}
      <a className="primary" href={"#/ong/" + org.id}>
        Ver ONG
      </a>
    </article>
  );
}
export function OpportunityCard({
  item,
  org,
  available,
  registration,
}: {
  item: Opportunity;
  org?: Organization;
  /** Vagas livres (mostrado quando não há inscrição). */
  available?: number;
  /** Inscrição da pessoa nesta vaga (tela "Meus voluntariados"). */
  registration?: Registration;
}) {
  return (
    <article className="opportunity-card">
      <div className="organization-top">
        <div className="opportunity-thumb">
          <img src={item.image || org?.cover || "/community.jpg"} alt="" />
        </div>
        <div className="opportunity-caption">
          <h3>{item.title}</h3>
          <p>
            <Leaf size={12} />
            {org?.name}
          </p>
          <p>
            <CalendarDays size={12} />
            {periodoDaVaga(item)} · {item.time}
          </p>
          {item.status === "Encerrado" && !registration && (
            <span className="status-badge status-encerrado">Encerrada</span>
          )}
          {registration ? (
            <span
              className={
                "status-badge status-" + registration.status.toLowerCase()
              }
            >
              {registration.status}
            </span>
          ) : (
            <>
              <p>
                <MapPin size={12} />
                {org ? cityOf(org) : ""}
              </p>
              <p>
                <HandHeart size={12} />
                {available} vagas disponíveis
              </p>
            </>
          )}
        </div>
      </div>
      <a
        className={registration ? "detail-link" : "primary"}
        href={"#/oportunidade/" + item.id}
      >
        {registration ? "Ver detalhes" : "Ver oportunidade"}
        {registration && <ChevronRight size={15} />}
      </a>
    </article>
  );
}
export function FilterChips({
  value,
  onChange,
  items,
  label,
}: {
  value: string;
  onChange: (value: string) => void;
  items: { value: string; label: string }[];
  label: string;
}) {
  return (
    <Tabs value={value} onValueChange={onChange} className="filter-chips">
      <TabsList aria-label={label}>
        {items.map((i) => (
          <TabsTrigger key={i.value} value={i.value}>
            {i.label}
          </TabsTrigger>
        ))}
      </TabsList>
    </Tabs>
  );
}
/** Pares [valor, rótulo], ex.: ["R$ 50,00", "Total doado"]. */
export type StatItem = [value: ReactNode, label: string];

export function ImpactStrip({ items }: { items: StatItem[] }) {
  return (
    <div className="impact-strip">
      {items.map(([value, label]) => (
        <div key={label}>
          <b>{value}</b>
          <span>{label}</span>
        </div>
      ))}
    </div>
  );
}
export function DonationHistoryCard({
  donation,
  org,
  money,
}: {
  donation: Donation;
  org?: Organization;
  money: (value: number) => string;
}) {
  return (
    <article className="donation-history-card">
      <img src={org?.image || "/setho.jpeg"} alt="" />
      <div>
        <h3>{org?.name}</h3>
        <p>
          <Leaf size={13} />
          {donation.targetTitle || "Apoio à organização"}
        </p>
        <p>
          <CalendarDays size={13} />
          {money(donation.amount)} · {donation.date}
        </p>
        <span className={"status-badge status-doacao-" + donation.status}>
          {donationStatusLabel[donation.status]}
        </span>
      </div>
    </article>
  );
}
export function NoticeCard({ notice }: { notice: Notification }) {
  const donation = /doaç/i.test(notice.text),
    volunteer = /volunt|inscri|oportunidade/i.test(notice.text);
  const Icon = donation ? Heart : volunteer ? HandHeart : Leaf;
  return (
    <article className={"notice-card " + (!notice.read ? "is-new" : "")}>
      <span className={"notice-icon " + (donation ? "coral" : "")}>
        <Icon size={21} />
      </span>
      <div>
        <h3>
          {donation
            ? "Doação confirmada"
            : /oportunidade/i.test(notice.text)
              ? "Nova oportunidade"
              : volunteer
                ? "Voluntariado"
                : "Atualização de projeto"}
        </h3>
        <p>{notice.text}</p>
        <small>{notice.date}</small>
      </div>
      {!notice.read && <span className="unread-dot" aria-label="Não lida" />}
    </article>
  );
}
