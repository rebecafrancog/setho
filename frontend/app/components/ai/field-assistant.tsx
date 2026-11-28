"use client";
/**
 * Ajuda da IA embaixo de um campo de texto da ONG (História, Descrição,
 * Missão, Principais necessidades).
 *
 * Serve a duas telas:
 * - "Cadastrar minha ONG": a conta ainda não existe, então a tela manda o
 *   `contexto` (nome, causa, cidade) que a pessoa já preencheu;
 * - "Editar minha ONG": sem `contexto`; a ONG está logada e a API usa os
 *   dados dela que estão no banco.
 *
 * "Melhorar com IA" reescreve no formato do campo (ex.: missão = uma frase);
 * "Corrigir erros" só arruma ortografia e gramática. A sugestão aparece
 * abaixo do campo e só substitui o texto se a pessoa clicar em "Usar".
 */
import {useState} from 'react';
import {Check, Sparkles, SpellCheck, X} from 'lucide-react';
import {repository, type AiResult} from '../../services/repository';
import {errorMessage} from '../../utils/errors';

type Contexto = {nome?: string; causa?: string; cidade?: string; estado?: string};

export function FieldAssistant({campo, texto, contexto, onUse}: {campo: string; texto: string; contexto?: Contexto; onUse: (novo: string) => void}) {
  const [busy, setBusy] = useState<'' | 'melhorar' | 'revisar'>('');
  const [error, setError] = useState('');
  const [result, setResult] = useState<AiResult | null>(null);
  const curto = texto.trim().length < 10;

  async function pedir(tarefa: 'melhorar' | 'revisar') {
    setError('');
    setResult(null);
    setBusy(tarefa);
    try {
      setResult(await (contexto
        ? repository.aiSignupHelp({tarefa, campo, texto, contexto})
        : repository.aiProfileHelp({tarefa, campo, texto})));
    } catch (e) {
      setError(errorMessage(e, 'Não foi possível consultar a IA agora. Tente novamente.'));
    } finally {
      setBusy('');
    }
  }

  return <div className="field-ai">
    <div className="field-ai-actions">
      <button type="button" className="ai-chip" disabled={curto || !!busy} onClick={() => pedir('melhorar')}>
        <Sparkles size={14}/>{busy === 'melhorar' ? 'Melhorando…' : 'Melhorar com IA'}
      </button>
      <button type="button" className="ai-chip" disabled={curto || !!busy} onClick={() => pedir('revisar')}>
        <SpellCheck size={14}/>{busy === 'revisar' ? 'Corrigindo…' : 'Corrigir erros'}
      </button>
    </div>
    {curto && !result && <small className="field-hint">Escreva algumas palavras e a IA ajuda a deixar o texto mais claro.</small>}
    {error && <p role="alert" className="error">{error}</p>}
    {result && <div className="field-ai-result" aria-live="polite">
      <small>Sugestão da IA</small>
      <p>{result.texto}</p>
      {result.alteracoes.length > 0 && <details>
        <summary>O que mudou ({result.alteracoes.length})</summary>
        <ul>{result.alteracoes.map((a, i) => <li key={i}><s>{a.antes}</s> → <b>{a.depois}</b>{a.motivo && <> · {a.motivo}</>}</li>)}</ul>
      </details>}
      {result.dicas.length > 0 && <ul className="field-ai-tips">{result.dicas.map((d) => <li key={d}>{d}</li>)}</ul>}
      <div className="field-ai-actions">
        <button type="button" className="ai-chip primary-chip" onClick={() => { onUse(result.texto); setResult(null); }}><Check size={14}/>Usar este texto</button>
        <button type="button" className="ai-chip" onClick={() => setResult(null)}><X size={14}/>Manter o meu</button>
      </div>
    </div>}
  </div>;
}
