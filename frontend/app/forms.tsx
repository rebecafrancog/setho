"use client";
import { Fragment, useEffect, useRef, useState, type ReactNode } from "react";
import { Check, Circle, CircleX, Eye, EyeOff, LoaderCircle } from "lucide-react";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import {
  ESTADOS,
  buscarCep,
  cnpjValido,
  cpfValido,
  formatarCep,
  formatarCnpj,
  formatarCpf,
  formatarTelefone,
  soDigitos,
  type EnderecoCep,
} from "./utilitarios/brasil";

/** Campos de documento: máscara enquanto digita e conferência dos dígitos antes de enviar. */
const DOCUMENTOS: Record<
  string,
  {
    formatar: (v: unknown) => string;
    valido: (v: unknown) => boolean;
    exemplo: string;
    erro: string;
  }
> = {
  cpf: {
    formatar: formatarCpf,
    valido: cpfValido,
    exemplo: "000.000.000-00",
    erro: "CPF inválido. Confira os 11 números.",
  },
  cnpj: {
    formatar: formatarCnpj,
    valido: cnpjValido,
    exemplo: "00.000.000/0000-00",
    erro: "CNPJ inválido. Confira os 14 números.",
  },
};
/** Senha nova (cadastro, troca e recuperação): as mesmas regras do backend (validacao.senha_forte). */
const REGRAS_SENHA: { texto: string; ok: (s: string) => boolean }[] = [
  { texto: "Pelo menos 8 caracteres", ok: (s) => s.length >= 8 },
  { texto: "Uma letra", ok: (s) => /\p{L}/u.test(s) },
  { texto: "Um número", ok: (s) => /\p{N}/u.test(s) },
  {
    texto: "Um caractere especial (como ! @ # $ %)",
    ok: (s) => /[^\p{L}\p{N}\s]/u.test(s),
  },
];

/** Nome de pessoa (campo do tipo 'nome'): só letras, com acentos, espaços, hífen, apóstrofo e ponto. */
const NOME_PERMITIDO = /^[\p{L}\s'’.-]+$/u;
const nomeValido = (v: string) =>
  NOME_PERMITIDO.test(v.trim()) && (v.match(/\p{L}/gu) ?? []).length >= 2;
/** Nome da ONG (campo do tipo 'nome-ong'): sem números, com pelo menos 2 letras. */
const nomeOngValido = (v: string) =>
  !/\p{N}/u.test(v) && (v.match(/\p{L}/gu) ?? []).length >= 2;
const semNumeros = (tipo?: string) => tipo === "nome" || tipo === "nome-ong";
/** Quantidade de vagas (campo do tipo 'vagas'): só números inteiros, o mesmo limite da API. */
const VAGAS_MAXIMAS = 10000;
import { mascaraReais, reaisParaMascara, valorDoTexto } from "./utilitarios/formatters";
/** Valor em reais (campo do tipo 'valor', ex.: meta de uma necessidade): só números e vírgula. */
const DIGITOS_DO_VALOR = 11; // até R$ 999.999.999,99
import { errorMessage } from "./utilitarios/errors";
import { api } from "./servicos/api";

/** Resultado da verificação de CPF, CNPJ ou e-mail durante o cadastro. */
type Checagem = {
  estado: "ok" | "erro" | "aviso" | "verificando";
  texto: string;
  /** E-mail corrigido sugerido ("ana@gmial.com" → "ana@gmail.com"). */
  sugestao?: string | null;
};
const EMAIL_OK = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
import { Spinner } from "@/components/ui/spinner";
import { SlowHint } from "./componentes/comum/slow-hint";

/** Opção de uma lista de escolha: texto simples ou valor + rótulo. */
export type ChoiceOption<T extends string = string> =
  | T
  | { value: T; label: string };

/** Um campo do formulário. */
export type FormField = {
  key: string;
  label: string;
  type?: string;
  optional?: boolean;
  options?: ChoiceOption[];
};

/** Valores do formulário, por chave do campo. */
export type FormValues = Record<string, string>;

const optionValue = <T extends string>(o: ChoiceOption<T>) =>
  typeof o === "string" ? o : o.value;
const optionLabel = (o: ChoiceOption) => (typeof o === "string" ? o : o.label);

function UfSelect({
  name,
  value,
  onChange,
  required,
}: {
  name: string;
  value: string;
  onChange: (v: string) => void;
  required: boolean;
}) {
  return (
    <div className="input-wrap">
      <select
        name={name}
        className="native-select"
        required={required}
        value={value || ""}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="" disabled>
          Selecione o estado
        </option>
        {ESTADOS.map((e) => (
          <option key={e.sigla} value={e.sigla}>
            {e.nome} ({e.sigla})
          </option>
        ))}
      </select>
    </div>
  );
}

function CepInput({
  name,
  value,
  onChange,
  onFound,
  required,
}: {
  name: string;
  value: string;
  onChange: (v: string) => void;
  onFound: (e: EnderecoCep) => void;
  required: boolean;
}) {
  const [status, setStatus] = useState("");
  const latest = useRef("");
  return (
    <>
      <div className="input-wrap">
        <input
          name={name}
          inputMode="numeric"
          autoComplete="postal-code"
          placeholder="00000-000"
          required={required}
          pattern="\d{5}-?\d{3}"
          title="CEP com 8 números"
          value={value || ""}
          onChange={async (e) => {
            const masked = formatarCep(e.target.value);
            onChange(masked);
            const digits = soDigitos(masked);
            latest.current = digits;
            if (digits.length !== 8) {
              setStatus("");
              return;
            }
            setStatus("Buscando endereço…");
            try {
              const found = await buscarCep(masked);
              if (latest.current !== digits) return;
              if (found) {
                onFound(found);
                setStatus("Endereço preenchido pelo CEP. Confira os dados.");
              } else
                setStatus(
                  "CEP não encontrado. Confira o número ou preencha o endereço.",
                );
            } catch {
              if (latest.current !== digits) return;
              setStatus(
                "Não foi possível consultar o CEP agora. Preencha o endereço.",
              );
            }
          }}
        />
      </div>
      {status && (
        <small className="field-hint" role="status">
          {status}
        </small>
      )}
    </>
  );
}

export function Choice<T extends string>({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: T;
  onChange: (value: T) => void;
  options: ChoiceOption<T>[];
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <Select
        value={value || "all"}
        onValueChange={(v) => onChange(v as T)}
      >
        <SelectTrigger className="select-control">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {options.map((o) => (
            <SelectItem key={optionValue(o)} value={optionValue(o)}>
              {optionLabel(o)}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </label>
  );
}
export function Form({
  fields,
  initial = {},
  submit = "Salvar",
  busyText = "Salvando…",
  onSubmit,
  beforeSubmit,
  below,
  verificar = [],
}: {
  fields: FormField[];
  /** Valores iniciais (ex.: os dados atuais da conta ou da ONG). */
  initial?: object;
  submit?: string;
  /** Texto do botão enquanto espera a resposta, ex.: "Entrando…". */
  busyText?: string;
  onSubmit: (values: FormValues) => Promise<void> | void;
  beforeSubmit?: ReactNode;
  below?: (
    field: FormField,
    value: string,
    change: (value: string) => void,
  ) => ReactNode;
  /**
   * Campos (chaves) de CPF, CNPJ ou e-mail que o cadastro confere enquanto a
   * pessoa digita: formato na hora e "já existe conta?" na API.
   */
  verificar?: string[];
}) {
  const [values, setValues] = useState<FormValues>(() => {
      const start: FormValues = {
        ...Object.fromEntries(
          fields.flatMap((f) =>
            f.options ? [[f.key, optionValue(f.options[0])]] : [],
          ),
        ),
        ...(initial as FormValues),
      };
      for (const f of fields) {
        if (f.type === "tel" && start[f.key])
          start[f.key] = formatarTelefone(start[f.key]);
        if (f.type === "cep" && start[f.key])
          start[f.key] = formatarCep(start[f.key]);
        if (f.type === "valor" && start[f.key] != null && start[f.key] !== "")
          start[f.key] = reaisParaMascara(start[f.key], DIGITOS_DO_VALOR);
        const documento = DOCUMENTOS[f.type ?? ""];
        if (documento && start[f.key])
          start[f.key] = documento.formatar(start[f.key]);
      }
      return start;
    }),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [visible, setVisible] = useState<Record<string, boolean>>({}),
    [checagem, setChecagem] = useState<Record<string, Checagem>>({});
  const espera = useRef<Record<string, ReturnType<typeof setTimeout>>>({});
  const ultima = useRef<Record<string, string>>({});
  useEffect(() => {
    const timers = espera.current;
    return () => Object.values(timers).forEach(clearTimeout);
  }, []);
  const marcar = (k: string, c: Checagem | null) =>
    setChecagem((s) => {
      const novo = { ...s };
      if (c) novo[k] = c;
      else delete novo[k];
      return novo;
    });
  /** CPF/CNPJ: dígitos na hora; e-mail: formato. Depois pergunta à API se já existe conta. */
  const checar = (f: FormField, valor: string) => {
    if (!verificar.includes(f.key)) return;
    const campo = f.type === "cpf" || f.type === "cnpj" ? f.type : f.type === "email" ? "email" : "";
    if (!campo) return;
    clearTimeout(espera.current[f.key]);
    ultima.current[f.key] = valor;
    const digitos = valor.replace(/\D/g, "");
    const completo = campo === "cpf" ? 11 : 14;
    if (!valor.trim() || (campo !== "email" && digitos.length < completo)) {
      marcar(f.key, null); // ainda digitando
      return;
    }
    const documento = DOCUMENTOS[campo];
    if (documento && !documento.valido(valor)) {
      marcar(f.key, { estado: "erro", texto: documento.erro });
      return;
    }
    espera.current[f.key] = setTimeout(async () => {
      if (campo === "email" && !EMAIL_OK.test(valor.trim())) {
        marcar(f.key, { estado: "erro", texto: "Informe um e-mail válido, como nome@exemplo.com" });
        return;
      }
      marcar(f.key, { estado: "verificando", texto: "Verificando…" });
      try {
        const r = await api<{
          valido: boolean;
          disponivel: boolean | null;
          mensagem: string;
          sugestao?: string | null;
        }>("/auth/verificar-cadastro", { method: "POST", body: JSON.stringify({ campo, valor }) });
        if (ultima.current[f.key] !== valor) return; // a pessoa já mudou o texto
        const estado = !(r.valido && r.disponivel) ? "erro" : r.sugestao ? "aviso" : "ok";
        marcar(f.key, { estado, texto: r.mensagem, sugestao: r.sugestao });
      } catch {
        if (ultima.current[f.key] === valor) marcar(f.key, null); // sem conexão: a API confere ao enviar
      }
    }, campo === "email" ? 700 : 400);
  };
  const newPassword = fields.some((f) => f.key === "confirm");
  const change = (k: string, v: string) =>
    setValues((s) => ({ ...s, [k]: v }));
  const fillAddress = (e: EnderecoCep) =>
    setValues((s) => {
      const next = { ...s };
      for (const [k, v] of Object.entries(e))
        if (v && fields.some((f) => f.key === k)) next[k] = v;
      return next;
    });
  return (
    <form
      className="form"
      onSubmit={async (e) => {
        e.preventDefault();
        const typed = Object.fromEntries(
          new FormData(e.currentTarget).entries(),
        ) as FormValues;
        const { confirm, ...submitted }: FormValues = { ...values, ...typed };
        setError("");
        const comErro = Object.values(checagem).find((c) => c.estado === "erro");
        if (comErro) {
          setError(comErro.texto);
          return;
        }
        if (confirm !== undefined && submitted.password !== confirm) {
          setError("As senhas precisam ser iguais.");
          return;
        }
        for (const f of fields) {
          const documento = DOCUMENTOS[f.type ?? ""];
          const valor = submitted[f.key] ?? "";
          if (documento && (valor || !f.optional) && !documento.valido(valor)) {
            setError(documento.erro);
            return;
          }
          if (
            f.type === "vagas" &&
            (!/^\d+$/.test(valor) || Number(valor) < 1 || Number(valor) > VAGAS_MAXIMAS)
          ) {
            setError(`${f.label}: informe um número inteiro de 1 a ${VAGAS_MAXIMAS.toLocaleString("pt-BR")}.`);
            return;
          }
          if (f.type === "nome-ong" && valor && !nomeOngValido(valor)) {
            setError(`${f.label}: não use números e informe pelo menos 2 letras.`);
            return;
          }
          if (f.type === "nome" && valor && !nomeValido(valor)) {
            setError(
              `${f.label}: use apenas letras, sem números ou símbolos.`,
            );
            return;
          }
        }
        for (const f of fields) {
          if (f.type !== "valor") continue;
          const valor = valorDoTexto(submitted[f.key] ?? "");
          if (!(valor > 0)) {
            setError(`${f.label}: informe um valor maior que zero.`);
            return;
          }
          submitted[f.key] = String(valor); // a API recebe com ponto: "1500.5"
        }
        if (newPassword && submitted.password !== undefined) {
          const falta = REGRAS_SENHA.filter((r) => !r.ok(submitted.password));
          if (falta.length) {
            setError(
              "A senha precisa ter: " +
                falta.map((r) => r.texto.toLowerCase()).join(", ") +
                ".",
            );
            return;
          }
        }
        setBusy(true);
        try {
          await onSubmit(submitted);
        } catch (e) {
          setError(errorMessage(e, "Não foi possível salvar. Tente novamente."));
        } finally {
          setBusy(false);
        }
      }}
    >
      {fields.map((f) =>
        f.options ? (
          <Choice
            key={f.key}
            label={f.label}
            value={values[f.key] || optionValue(f.options[0])}
            options={f.options}
            onChange={(v) => change(f.key, v)}
          />
        ) : (
          <Fragment key={f.key}>
            <label className="field">
              <span>
                {f.label}
                {f.optional ? " (opcional)" : ""}
              </span>
              {f.type === "uf" ? (
                <UfSelect
                  name={f.key}
                  required={!f.optional}
                  value={values[f.key]}
                  onChange={(v) => change(f.key, v)}
                />
              ) : f.type === "cep" ? (
                <CepInput
                  name={f.key}
                  required={!f.optional}
                  value={values[f.key]}
                  onChange={(v) => change(f.key, v)}
                  onFound={fillAddress}
                />
              ) : f.type === "textarea" ? (
                <textarea
                  name={f.key}
                  required={!f.optional}
                  value={values[f.key] || ""}
                  onChange={(e) => change(f.key, e.target.value)}
                  rows={4}
                />
              ) : f.type === "file" ? (
                <input
                  type="file"
                  accept="image/*"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    if (file.size > 2000000) {
                      setError("Escolha uma imagem de até 2 MB.");
                      e.target.value = "";
                      return;
                    }
                    setError("");
                    const r = new FileReader();
                    r.onload = () => change(f.key, String(r.result));
                    r.readAsDataURL(file);
                  }}
                />
              ) : (
                <div
                  className={
                    "input-wrap" +
                    (checagem[f.key]?.estado === "ok"
                      ? " campo-ok"
                      : checagem[f.key]?.estado === "erro"
                        ? " campo-erro"
                        : checagem[f.key]?.estado === "aviso"
                          ? " campo-aviso"
                          : "")
                  }
                >
                  <input
                    name={f.key}
                    aria-invalid={checagem[f.key]?.estado === "erro" || undefined}
                    type={
                      (f.type === "password" && visible[f.key]) ||
                      DOCUMENTOS[f.type ?? ""] ||
                      semNumeros(f.type) ||
                      f.type === "vagas" ||
                      f.type === "valor" ||
                      f.type === "codigo"
                        ? "text"
                        : f.type || "text"
                    }
                    required={!f.optional}
                    min={f.type === "number" ? 1 : undefined}
                    minLength={
                      f.type === "password" && newPassword && f.key === "password"
                        ? 8
                        : undefined
                    }
                    value={values[f.key] || ""}
                    onChange={(e) => {
                      const novo =
                        f.type === "tel"
                          ? formatarTelefone(e.target.value)
                          : DOCUMENTOS[f.type ?? ""]
                            ? DOCUMENTOS[f.type ?? ""].formatar(e.target.value)
                            : semNumeros(f.type)
                              ? e.target.value.replace(/\p{N}/gu, "")
                              : f.type === "vagas"
                                ? e.target.value.replace(/\D/g, "").replace(/^0+/, "").slice(0, 5)
                                : f.type === "valor"
                                  ? mascaraReais(e.target.value, DIGITOS_DO_VALOR)
                                  : f.type === "codigo"
                                    ? e.target.value.replace(/\D/g, "").slice(0, 6)
                                    : e.target.value;
                      change(f.key, novo);
                      checar(f, novo);
                    }}
                    inputMode={
                      f.type === "tel"
                        ? "tel"
                        : DOCUMENTOS[f.type ?? ""] || f.type === "vagas" || f.type === "codigo"
                          ? "numeric"
                          : f.type === "valor"
                            ? "decimal"
                            : undefined
                    }
                    placeholder={
                      f.type === "tel"
                        ? "(00) 00000-0000"
                        : f.type === "vagas"
                          ? "Ex.: 5"
                          : f.type === "valor"
                            ? "R$ 0,00"
                            : f.type === "codigo"
                              ? "000000"
                              : DOCUMENTOS[f.type ?? ""]?.exemplo
                    }
                    autoComplete={
                      f.type === "password"
                        ? newPassword
                          ? "new-password"
                          : "current-password"
                        : f.key === "email"
                          ? "email"
                          : f.type === "tel"
                            ? "tel"
                            : f.type === "nome"
                              ? "name"
                              : f.type === "nome-ong"
                                ? "organization"
                                : f.type === "codigo"
                                  ? "one-time-code"
                                  : undefined
                    }
                  />
                  {f.type === "password" && (
                    <button
                      type="button"
                      className="password-toggle"
                      aria-label={
                        (visible[f.key] ? "Ocultar " : "Mostrar ") +
                        f.label.toLowerCase()
                      }
                      onClick={() =>
                        setVisible((v) => ({ ...v, [f.key]: !v[f.key] }))
                      }
                    >
                      {visible[f.key] ? (
                        <EyeOff size={18} />
                      ) : (
                        <Eye size={18} />
                      )}
                    </button>
                  )}
                </div>
              )}
            </label>
            {checagem[f.key] && (
              <small className={"field-check " + checagem[f.key].estado} role="status">
                {checagem[f.key].estado === "ok" ? (
                  <Check size={14} aria-hidden="true" />
                ) : checagem[f.key].estado === "erro" || checagem[f.key].estado === "aviso" ? (
                  <CircleX size={14} aria-hidden="true" />
                ) : (
                  <LoaderCircle size={14} aria-hidden="true" className="girando" />
                )}
                <span>
                  {checagem[f.key].texto}
                  {checagem[f.key].sugestao && (
                    <>
                      {" "}
                      <button
                        type="button"
                        className="usar-sugestao"
                        onClick={() => {
                          const corrigido = checagem[f.key].sugestao!;
                          change(f.key, corrigido);
                          checar(f, corrigido);
                        }}
                      >
                        Usar {checagem[f.key].sugestao}
                      </button>
                    </>
                  )}
                </span>
              </small>
            )}
            {newPassword && f.key === "password" && (
              <ul className="password-rules" aria-label="Requisitos da senha">
                {REGRAS_SENHA.map((r) => {
                  const ok = r.ok(values.password || "");
                  return (
                    <li key={r.texto} className={ok ? "ok" : undefined}>
                      {ok ? (
                        <Check size={14} aria-hidden="true" />
                      ) : (
                        <Circle size={14} aria-hidden="true" />
                      )}
                      {r.texto}
                      <span className="sr-only">{ok ? " (cumprido)" : " (pendente)"}</span>
                    </li>
                  );
                })}
              </ul>
            )}
            {below?.(f, values[f.key] || "", (v: string) => change(f.key, v))}
          </Fragment>
        ),
      )}
      {beforeSubmit}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button className="primary" disabled={busy} aria-busy={busy}>
        {busy ? (
          <>
            <Spinner aria-hidden="true" />
            {busyText}
          </>
        ) : (
          submit
        )}
      </button>
      {busy && <SlowHint />}
    </form>
  );
}
export const field = (
  key: string,
  label: string,
  type = "text",
  optional = false,
) => ({ key, label, type, optional });
