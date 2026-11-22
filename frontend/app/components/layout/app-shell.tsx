"use client";

import {useState, type ReactNode} from 'react';
import {ArrowLeft, Bell, Building2, ChevronRight, ClipboardList, HandHeart, Heart, Home, Menu, Search, UserRound} from 'lucide-react';
import {Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger} from '@/components/ui/sheet';
import {Toaster} from '@/components/ui/sonner';
import {accountHome} from '../../auth';
import type {Account, Notification} from '../../models/setho';
import type {LucideIcon} from 'lucide-react';
import {Spinner} from '@/components/ui/spinner';
import {SlowHint} from '../common/slow-hint';

interface AppShellProps {
  user: Account | null;
  admin: boolean;
  ready: boolean;
  route: string;
  notifications: Notification[];
  children: ReactNode;
}

type NavigationItem = [LucideIcon, string, string];

const userMenu = [
  ['inicio', 'Início'], ['ongs', 'ONGs'], ['voluntariado', 'Voluntariar'],
  ['projetos', 'Projetos'], ['doacoes', 'Doações'],
  ['meus-voluntariados', 'Meus voluntariados'], ['perfil', 'Perfil'],
];

const adminMenu = [
  ['painel', 'Painel'], ['minha-ong', 'Minha ONG'],
  ['gerenciar/needs', 'Necessidades'], ['gerenciar/projects', 'Projetos'],
  ['gerenciar/opportunities', 'Oportunidades de voluntariado'],
  ['inscritos', 'Voluntários inscritos'], ['recebidas', 'Doações recebidas'],
  ['notificacoes', 'Notificações'], ['perfil', 'Perfil'],
];

export function AppShell({user, admin, ready, route, notifications, children}: AppShellProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const page = route.split('/')[0] || 'landing';
  const nav: NavigationItem[] = admin
    ? [[Home, 'Painel', 'painel'], [Building2, 'Minha ONG', 'minha-ong'], [ClipboardList, 'Necessidades', 'gerenciar/needs'], [HandHeart, 'Voluntários', 'inscritos'], [Heart, 'Doações', 'recebidas'], [UserRound, 'Perfil', 'perfil']]
    : [[Home, 'Início', user ? 'inicio' : ''], [Search, 'ONGs', 'ongs'], [HandHeart, 'Voluntariar', 'voluntariado'], [Heart, 'Doações', 'doacoes'], [UserRound, 'Perfil', 'perfil']];

  const hasUnreadNotification = notifications.some(
    notification => !notification.read &&
      (notification.owner === user?.id || notification.owner === user?.org),
  );

  return <div className={(user && ready ? 'phone authenticated ' : 'phone public ') + (admin ? 'admin-look ' : 'user-look ') + 'page-' + page}>
    <header>
      <a href={user ? '#/' + accountHome(user.role) : '#/'}>
        <img src="/setho.jpeg" alt="SETHO — juntos por um futuro melhor"/>
      </a>
      {ready && user && <div>
        {!admin && <a className="header-profile" href="#/perfil" aria-label="Meu perfil">
          {user.photo ? <img src={user.photo} alt=""/> : <UserRound size={20}/>} 
        </a>}
        <a className="header-icon-button" aria-label="Notificações" href="#/notificacoes">
          <Bell size={21}/>{hasUnreadNotification && <span className="notification-dot"/>}
        </a>
        <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
          <SheetTrigger asChild><button aria-label="Abrir menu"><Menu/></button></SheetTrigger>
          <SheetContent className="mobile-menu">
            <SheetHeader><SheetTitle>SETHO</SheetTitle></SheetHeader>
            {(admin ? adminMenu : userMenu).map(([path, text]) =>
              <a className="menu-link" key={path} href={'#/' + path} onClick={() => setMenuOpen(false)}>
                {text}<ChevronRight size={16}/>
              </a>)}
          </SheetContent>
        </Sheet>
      </div>}
    </header>

    <main>
      {!ready ? <div className="app-loading">
        <p><Spinner aria-hidden="true"/>Preparando seu SETHO…</p>
        <SlowHint/>
      </div> : <>
        {route && <button className="back" onClick={historyBack}><ArrowLeft size={16}/>Voltar</button>}
        {children}
        <footer>
          <span>SETHO · juntos por um futuro melhor · <a href="/privacidade">Política de Privacidade</a></span>
          {showSupport(route) && <p className="footer-support">
            O SETHO é mantido por estudantes. Gostou?{' '}
            <a href="#/apoiar">Seja Apoiador SETHO</a>.
            {' '}O apoio vai para a manutenção da plataforma, não para as ONGs.
          </p>}
        </footer>
      </>}
    </main>

    {ready && user && <nav className="bottom" aria-label="Navegação principal">
      {nav.map(([Icon, text, path]) =>
        <a className={route === path ? 'active' : ''} href={'#/' + path} key={path}>
          <Icon size={20}/><span>{text}</span>
        </a>)}
    </nav>}
    <Toaster position="top-center"/>
  </div>;
}

// Link do "Apoie o projeto" no rodapé: campanha da equipe no Apoia.se.
// Pode ser trocado sem mexer no código com NEXT_PUBLIC_APOIO_URL=... no .env.local.
export const SUPPORT_URL = process.env.NEXT_PUBLIC_APOIO_URL || 'https://apoia.se/setho';

// O aviso de apoio NÃO aparece no fluxo de doação, para ninguém confundir
// o apoio à plataforma com a doação para a ONG.
function showSupport(route: string) {
  const page = route.split('/')[0];
  return !['doar', 'pix', 'sucesso', 'apoiar', 'admin'].includes(page);
}

function historyBack() {
  if (window.history.length > 1) window.history.back();
  else location.hash = '/';
}
