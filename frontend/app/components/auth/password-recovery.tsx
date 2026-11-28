"use client";

import {useEffect, useState} from 'react';
import {MailCheck, MessageCircle, Smartphone} from 'lucide-react';
import {toast} from 'sonner';
import {Form, field} from '../../forms';
import {go} from '../../hooks/use-hash-route';
import {repository, type RecoveryChannel} from '../../services/repository';
import {errorMessage} from '../../utils/errors';
import {validarSenha} from '../../utils/validacao';

type Canal = RecoveryChannel;

const NOMES: Record<Canal, string> = {
  email: 'E-mail',
  sms: 'SMS para o celular cadastrado',
  whatsapp: 'WhatsApp cadastrado na conta',
};

/**
 * Página "Recuperar acesso", em duas etapas:
 *  1. a pessoa informa o e-mail e escolhe receber o código por e-mail, por
 *     SMS ou pelo WhatsApp da conta (só aparecem as formas que o servidor
 *     tem configuradas); o backend envia um código de 6 dígitos;
 *  2. ela digita o código e escolhe a nova senha.
 * A mensagem da etapa 1 é sempre a mesma (exista a conta ou não), e a tela
 * nunca mostra o número do WhatsApp: assim ninguém descobre quais e-mails
 * têm conta no SETHO.
 */
export function PasswordRecovery() {
  const [email, setEmail] = useState('');
  const [canal, setCanal] = useState<Canal>('email');
  const [message, setMessage] = useState('');
  // Formas de envio disponíveis. Começa só com e-mail, que sempre existe.
  const [canais, setCanais] = useState<Canal[]>(['email']);

  useEffect(() => {
    let ativo = true;
    repository.recoveryChannels()
      .then((d) => ativo && setCanais((['email', 'sms', 'whatsapp'] as Canal[]).filter((c) => d[c])))
      .catch(() => undefined);
    return () => { ativo = false; };
  }, []);

  if (!email) {
    return <Form
      key="email"
      submit="Enviar código"
      busyText="Enviando código…"
      fields={[
        field('email', 'E-mail cadastrado', 'email'),
        // Com uma forma só (e-mail), não há o que escolher.
        ...(canais.length > 1
          ? [{key: 'canal', label: 'Receber o código por', options: canais.map((c) => ({value: c, label: NOMES[c]}))}]
          : []),
      ]}
      onSubmit={async (v) => {
        const escolhido: Canal = canais.includes(v.canal as Canal) ? (v.canal as Canal) : 'email';
        const payload = await repository.requestPasswordReset(v.email, escolhido);
        setMessage(payload.message);
        setCanal(escolhido);
        setEmail(v.email.trim().toLowerCase());
      }}
    />;
  }

  const Icone = canal === 'whatsapp' ? MessageCircle : canal === 'sms' ? Smartphone : MailCheck;
  return <>
    <p className="note recovery-sent"><Icone size={18}/>{message}</p>
    <p className="note">
      {canal === 'whatsapp'
        ? <>Confira o WhatsApp cadastrado na conta de <b>{email}</b>.</>
        : canal === 'sms'
          ? <>Confira as mensagens (SMS) do celular cadastrado na conta de <b>{email}</b>.</>
          : <>Código enviado para <b>{email}</b>.</>}
      {' '}Ele vale por 15 minutos.
    </p>
    <Form
      key="codigo"
      submit="Criar nova senha"
      fields={[
        field('code', 'Código de 6 dígitos'),
        {...field('password', 'Nova senha', 'password'), check: (v) => validarSenha(v, email)},
        field('confirm', 'Confirmar nova senha', 'password'),
      ]}
      onSubmit={async (v) => {
        const code = String(v.code).replace(/\D/g, '');
        if (code.length !== 6) throw new Error('O código tem 6 números.');
        const payload = await repository.resetPassword(email, code, v.password);
        toast.success(payload.message);
        go('entrar');
      }}
    />
    <button className="text-button" onClick={async () => {
      try {
        const payload = await repository.requestPasswordReset(email, canal);
        setMessage(payload.message);
        toast.info('Se for possível, um novo código foi enviado. Aguarde 1 minuto entre pedidos.');
      } catch (e) {
        toast.error(errorMessage(e, 'Não foi possível reenviar o código. Tente novamente.'));
      }
    }}>Reenviar código</button>
    <button className="text-button" onClick={() => { setEmail(''); setMessage(''); setCanal('email'); }}>Usar outro e-mail ou forma de envio</button>
  </>;
}
