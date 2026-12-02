import type { AccountRole } from "./modelos/setho";

export const accountHome = (role: AccountRole) =>
  role === "ong" ? "painel" : "inicio";

export function allowedAccountRoute(route: string, role: AccountRole) {
  const page = route.split("/")[0];
  const management = [
    "painel",
    "minha-ong",
    "editar-ong",
    "gerenciar",
    "novo",
    "editar",
    "inscritos",
    "recebidas",
    "assistente",
  ];
  const personal = ["inicio", "doacoes", "meus-voluntariados", "apoiadas"];
  // Logado não vê a apresentação nem o login: vai direto para a própria área.
  if (page === "" || page === "entrar") return accountHome(role);
  if (role === "user" && management.includes(page)) return "inicio";
  if (role === "ong" && personal.includes(page)) return "painel";
  return route;
}
