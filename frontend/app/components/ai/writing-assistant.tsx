"use client";
/**
 * Assistente de Escrita com IA (área da ONG).
 *
 * A tela só coleta o pedido e mostra o resultado. Quem conversa com o
 * modelo de IA é o backend (POST /api/ong/ia/escrever), porque a chave
 * da API não pode ficar exposta no navegador.
 */
import {useEffect, useState} from 'react';
import {Copy, Sparkles, Lightbulb, Check} from 'lucide-react';
import {toast} from 'sonner';
import {Choice} from '../../forms';
import {errorMessage} from '../../utils/errors';
import {repository, type AiChannel, type AiResult, type AiTask, type AiTone} from '../../services/repository';

const tasks: {value: AiTask; label: string}[] = [
  {value: 'divulgar', label: 'Criar divulgação'},
  {value: 'revisar', label: 'Revisar erros'},
  {value: 'melhorar', label: 'Melhorar texto'},
];
const channels: {value: AiChannel; label: string}[] = [
  {value: 'instagram', label: 'Instagram'},
  {value: 'whatsapp', label: 'WhatsApp'},
  {value: 'site', label: 'Site / perfil'},
];
const tones: {value: AiTone; label: string}[] = [
  {value: 'acolhedor', label: 'Acolhedor'},
  {value: 'animado', label: 'Animado'},
  {value: 'formal', label: 'Formal'},
];
const hints: Record<AiTask, string> = {
  divulgar: 'Conte em poucas palavras o que precisa divulgar: a campanha, a meta, a data, como ajudar.',
  revisar: 'Cole o texto que você já escreveu. A IA corrige os erros e mostra cada correção.',
  melhorar: 'Cole a descrição atual. A IA reescreve deixando mais clara e convincente, sem mudar os fatos.',
};

export function WritingAssistant({initialText = '', initialTask = 'divulgar'}: {initialText?: string; initialTask?: AiTask}) {
  const [task, setTask] = useState<AiTask>(initialTask);
  const [channel, setChannel] = useState<AiChannel>('instagram');
  const [tone, setTone] = useState<AiTone>('acolhedor');
  const [text, setText] = useState(initialText);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<AiResult | null>(null);
  const [configured, setConfigured] = useState<boolean | null>(null);

  useEffect(() => {
    repository.aiStatus().then((s) => setConfigured(s.configurada)).catch(() => setConfigured(null));
  }, []);

  async function generate() {
    setError('');
    setBusy(true);
    try {
      setResult(await repository.aiWrite({tarefa: task, texto: text, canal: channel, tom: tone}));
    } catch (e) {
      setError(errorMessage(e, 'Não foi possível gerar o texto agora. Tente novamente.'));
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(result.texto);
      toast.success('Texto copiado');
    } catch {
      toast.error('Não foi possível copiar. Selecione o texto manualmente.');
    }
  }

  return <div className="ai-assistant">
    {configured === false && <p role="alert" className="error">O servidor ainda não tem uma chave de IA configurada (GEMINI_API_KEY).</p>}
    <div className="filter-grid">
      <Choice label="O que você quer fazer?" value={task} onChange={(v) => { setTask(v); setResult(null); }} options={tasks}/>
      {task !== 'revisar' && <Choice label="Onde vai publicar?" value={channel} onChange={setChannel} options={channels}/>}
      <Choice label="Tom" value={tone} onChange={setTone} options={tones}/>
    </div>
    <label className="field">
      <span>{task === 'divulgar' ? 'Informações para a divulgação' : 'Seu texto'}</span>
      <textarea rows={7} maxLength={4000} value={text} onChange={(e) => setText(e.target.value)} placeholder={hints[task]}/>
      <small className="note">{hints[task]} ({text.length}/4000)</small>
    </label>
    {error && <p role="alert" className="error">{error}</p>}
    <button className="primary" disabled={busy || text.trim().length < 10} onClick={generate}>
      <Sparkles size={18}/>{busy ? 'A IA está escrevendo…' : 'Gerar com IA'}
    </button>

    {result && <section className="card ai-result" aria-live="polite">
      <div className="between"><h2>Texto sugerido</h2><span className="tag">Gerado por IA</span></div>
      <p className="ai-text">{result.texto}</p>
      <button className="secondary" onClick={copy}><Copy size={16}/>Copiar texto</button>

      {result.alteracoes.length > 0 && <>
        <h3>{task === 'revisar' ? 'Correções feitas' : 'O que mudou'}</h3>
        <ul className="ai-changes">
          {result.alteracoes.map((a, i) => <li key={i}>
            <Check size={14}/> <s>{a.antes}</s> → <b>{a.depois}</b><br/><small>{a.motivo}</small>
          </li>)}
        </ul>
      </>}

      {result.dicas.length > 0 && <>
        <h3><Lightbulb size={16}/> Dicas para dar mais resultado</h3>
        <ul>{result.dicas.map((d, i) => <li key={i}>{d}</li>)}</ul>
      </>}

      <p className="note">Revise antes de publicar: a IA pode errar. Confira nomes, valores e datas.</p>
    </section>}
  </div>;
}
