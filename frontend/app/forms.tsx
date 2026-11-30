"use client";
import { Fragment, useRef, useState, type ReactNode } from "react";
import { Check, Circle, Eye, EyeOff } from "lucide-react";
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
} from "./utils/brasil";

/**
 * Campos de documento: máscara enquanto digita e conferência dos dígitos
 * antes de enviar. O backend confere de novo (e também se já está em uso).
 */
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
/**
 * Senha nova (cadastro, troca e recuperação): as mesmas regras do backend
 * (validacao.senha_forte). A lista aparece embaixo do campo e vai marcando
 * cada regra cumprida enquanto a pessoa digita.
 */
const REGRAS_SENHA: { texto: string; ok: (s: string) => boolean }[] = [
  { texto: "Pelo menos 8 caracteres", ok: (s) => s.length >= 8 },
  { texto: "Uma letra", ok: (s) => /\p{L}/u.test(s) },
  { texto: "Um número", ok: (s) => /\p{N}/u.test(s) },
  {
    texto: "Um caractere especial (como ! @ # $ %)",
    ok: (s) => /[^\p{L}\p{N}\s]/u.test(s),
  },
];

/**
 * Nome de pessoa (campo do tipo 'nome'): só letras, com acentos, espaços,
 * hífen, apóstrofo e ponto. Números são apagados enquanto a pessoa digita.
 */
const NOME_PERMITIDO = /^[\p{L}\s'’.-]+$/u;
const nomeValido = (v: string) =>
  NOME_PERMITIDO.test(v.trim()) && (v.match(/\p{L}/gu) ?? []).length >= 2;
import { errorMessage } from "./utils/errors";
import { Spinner } from "@/components/ui/spinner";
import { SlowHint } from "./components/common/slow-hint";

/** Opção de uma lista de escolha: texto simples ou valor + rótulo. */
export type ChoiceOption<T extends string = string> =
  | T
  | { value: T; label: string };

/**
 * Um campo do formulário. "type" segue os tipos do <input> (text, email,
 * password, tel, number, date, time) mais os especiais: textarea, file
 * (imagem), cep e uf. Com "options", vira uma lista de escolha.
 */
export type FormField = {
  key: string;
  label: string;
  type?: string;
  optional?: boolean;
  options?: ChoiceOption[];
};

/**
 * Valores do formulário, por chave do campo. Os campos sempre são lidos e
 * enviados como texto (é o que o <input> devolve).
 */
export type FormValues = Record<string, string>;

const optionValue = <T extends string>(o: ChoiceOption<T>) =>
  typeof o === "string" ? o : o.value;
const optionLabel = (o: ChoiceOption) => (typeof o === "string" ? o : o.label);

// Lista dos 27 estados (campo do tipo 'uf'). Select nativo: funciona bem no celular.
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

// CEP (campo do tipo 'cep'): máscara 00000-000 e, com 8 números, busca o endereço no ViaCEP.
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
  // Guarda o CEP da busca mais recente: respostas de buscas antigas são ignoradas.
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
        // O Select só devolve valores das opções abaixo, que são do tipo T.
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
// below(campo, valor, alterar): algo para mostrar embaixo de um campo (ex.: ajuda da IA).
export function Form({
  fields,
  initial = {},
  submit = "Salvar",
  busyText = "Salvando…",
  onSubmit,
  beforeSubmit,
  below,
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
}) {
  const [values, setValues] = useState<FormValues>(() => {
      const start: FormValues = {
        ...Object.fromEntries(
          fields.flatMap((f) =>
            f.options ? [[f.key, optionValue(f.options[0])]] : [],
          ),
        ),
        // Os dados iniciais vêm de modelos (Account, Organization...) e podem
        // ter números; os campos do formulário trabalham com o valor como texto.
        ...(initial as FormValues),
      };
      for (const f of fields) {
        if (f.type === "tel" && start[f.key])
          start[f.key] = formatarTelefone(start[f.key]);
        if (f.type === "cep" && start[f.key])
          start[f.key] = formatarCep(start[f.key]);
        const documento = DOCUMENTOS[f.type ?? ""];
        if (documento && start[f.key])
          start[f.key] = documento.formatar(start[f.key]);
      }
      return start;
    }),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [visible, setVisible] = useState<Record<string, boolean>>({});
  // Formulário com "Confirmar senha" é de criação/troca de senha; sem ele, é login.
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
        // Sem arquivos com "name" no formulário, o FormData só tem texto.
        const typed = Object.fromEntries(
          new FormData(e.currentTarget).entries(),
        ) as FormValues;
        const { confirm, ...submitted }: FormValues = { ...values, ...typed };
        setError("");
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
          if (f.type === "nome" && valor && !nomeValido(valor)) {
            setError(
              `${f.label}: use apenas letras, sem números ou símbolos.`,
            );
            return;
          }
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
                <div className="input-wrap">
                  <input
                    name={f.key}
                    type={
                      (f.type === "password" && visible[f.key]) ||
                      DOCUMENTOS[f.type ?? ""] ||
                      f.type === "nome"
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
                    onChange={(e) =>
                      change(
                        f.key,
                        f.type === "tel"
                          ? formatarTelefone(e.target.value)
                          : DOCUMENTOS[f.type ?? ""]
                            ? DOCUMENTOS[f.type ?? ""].formatar(e.target.value)
                            : f.type === "nome"
                              ? e.target.value.replace(/\p{N}/gu, "")
                              : e.target.value,
                      )
                    }
                    inputMode={
                      f.type === "tel"
                        ? "tel"
                        : DOCUMENTOS[f.type ?? ""]
                          ? "numeric"
                          : undefined
                    }
                    placeholder={
                      f.type === "tel"
                        ? "(00) 00000-0000"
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
