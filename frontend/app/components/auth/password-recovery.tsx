"use client";

import {useState} from 'react';
import {MailCheck} from 'lucide-react';
import {toast} from 'sonner';
import {Form, field} from '../../forms';
import {go} from '../../hooks/use-hash-route';
import {repository} from '../../services/repository';
import {validarSenha} from '../../utils/validacao';

/**
 * Página "Recuperar acesso", em duas etapas:
 *  1. a pessoa informa o e-mail e o backend envia um código de 6 dígitos;
 *  2. ela digita o código e escolhe a nova senha.
 * A mensagem da etapa 1 é sempre a mesma (exista a conta ou não), por segurança.
 */
export function PasswordRecovery() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');

  if (!email) {
    return <Form
      key="email"
      submit="Enviar código"
      fields={[field('email', 'E-mail cadastrado', 'email')]}
      onSubmit={async (v: any) => {
        const payload = await repository.requestPasswordReset(v.email);
        setMessage(payload.message);
        setEmail(v.email.trim().toLowerCase());
      }}
    />;
  }

  return <>
    <p className="note recovery-sent"><MailCheck size={18}/>{message}</p>
    <p className="note">Código enviado para <b>{email}</b>. Ele vale por 15 minutos.</p>
    <Form
      key="codigo"
      submit="Criar nova senha"
      fields={[
        field('code', 'Código de 6 dígitos'),
        {...field('password', 'Nova senha', 'new-password'), check: (v: unknown) => validarSenha(v, email)},
        field('confirm', 'Confirmar nova senha', 'new-password'),
      ]}
      onSubmit={async (v: any) => {
        const code = String(v.code).replace(/\D/g, '');
        if (code.length !== 6) throw new Error('O código tem 6 números.');
        const payload = await repository.resetPassword(email, code, v.password);
        toast.success(payload.message);
        go('entrar');
      }}
    />
    <button className="text-button" onClick={async () => {
      try {
        const payload = await repository.requestPasswordReset(email);
        setMessage(payload.message);
        toast.info('Se for possível, um novo código foi enviado. Aguarde 1 minuto entre pedidos.');
      } catch (e: any) {
        toast.error(e.message);
      }
    }}>Reenviar código</button>
    <button className="text-button" onClick={() => { setEmail(''); setMessage(''); }}>Usar outro e-mail</button>
  </>;
}
