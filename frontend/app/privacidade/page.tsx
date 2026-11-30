import type { Metadata } from "next";
import Link from "next/link";

/**
 * Política de Privacidade do SETHO (/privacidade).
 *
 * Página própria (fora do app de telas com #/): abre direto, sem login e sem
 * depender da API. É o endereço informado à Meta e a outros serviços que
 * pedem uma política de privacidade.
 *
 * O texto descreve o que o SETHO faz de verdade com os dados. Se o sistema
 * mudar (novo dado guardado, novo serviço usado), atualize esta página e a
 * data de "Última atualização".
 */

/** E-mail do projeto para pedidos sobre dados pessoais (direitos da LGPD). */
const EMAIL_CONTATO = "rebecafrancog@gmail.com";
const ATUALIZADA_EM = "29 de novembro de 2026";

export const metadata: Metadata = {
  title: "Política de Privacidade · SETHO",
  description: "Como o SETHO coleta, usa e protege os seus dados pessoais.",
};

export default function PoliticaDePrivacidade() {
  return (
    <main className="privacy-page">
      <Link className="privacy-home" href="/">
        <img src="/setho.jpeg" alt="" width={40} height={40} />
        <span>SETHO</span>
      </Link>

      <h1>Política de Privacidade</h1>
      <p className="privacy-updated">Última atualização: {ATUALIZADA_EM}</p>

      <p>
        O SETHO é uma plataforma que conecta ONGs a pessoas que querem doar e
        ser voluntárias. Esta página explica, em linguagem simples, quais dados
        pessoais coletamos, para que usamos, com quem compartilhamos e quais
        são os seus direitos, de acordo com a Lei Geral de Proteção de Dados
        (LGPD, Lei nº 13.709/2018).
      </p>

      <h2>1. Quem é responsável pelos seus dados</h2>
      <p>
        A equipe do projeto SETHO, desenvolvido como Projeto Integrador do
        curso de Análise e Desenvolvimento de Sistemas. Para qualquer assunto
        sobre os seus dados, escreva para{" "}
        <a href={`mailto:${EMAIL_CONTATO}`}>{EMAIL_CONTATO}</a>.
      </p>

      <h2>2. Quais dados coletamos</h2>
      <h3>Ao criar uma conta de voluntário ou doador</h3>
      <ul>
        <li>Nome, e-mail e senha (a senha é guardada criptografada, em forma de hash: nem a equipe consegue lê-la).</li>
        <li>CPF, para evitar contas falsas ou duplicadas.</li>
        <li>Cidade, estado, CEP e WhatsApp.</li>
        <li>Foto de perfil, se você escolher enviar uma.</li>
      </ul>
      <h3>Ao cadastrar uma ONG</h3>
      <ul>
        <li>Nome e e-mail da pessoa responsável, e a senha (criptografada).</li>
        <li>Dados da organização: nome, CNPJ, área de atuação, endereço, bairro, cidade, estado, CEP, WhatsApp, história, descrição, missão, principais necessidades, logo, capa e, se a ONG quiser, uma chave Pix.</li>
      </ul>
      <h3>Enquanto você usa o SETHO</h3>
      <ul>
        <li>Doações registradas (valor, data, ONG, campanha e se a ONG confirmou o recebimento).</li>
        <li>Inscrições em vagas de voluntariado e a situação de cada uma.</li>
        <li>ONGs favoritas e notificações.</li>
        <li>Pedidos do selo Apoiador SETHO (com o e-mail usado no Apoia.se).</li>
        <li>Textos que você escreve nas ferramentas de inteligência artificial.</li>
        <li>Códigos de recuperação de senha (guardados criptografados e válidos por 15 minutos).</li>
        <li>Tentativas de login com senha errada, por alguns minutos, para bloquear quem tenta adivinhar senhas.</li>
        <li>Se você entrar com o Google: o nome, o e-mail confirmado pelo Google e um código que identifica a sua conta Google. A sua senha do Google nunca chega ao SETHO.</li>
      </ul>

      <h2>3. Para que usamos os seus dados</h2>
      <ul>
        <li><b>Funcionar a sua conta</b> (cadastro, login, perfil, doações, voluntariado, favoritos e notificações). Base legal: execução do serviço que você pediu ao se cadastrar.</li>
        <li><b>Segurança</b> (conferir o CPF ou o CNPJ, evitar cadastros repetidos, bloquear tentativas de invasão e recuperar o acesso à conta). Base legal: legítimo interesse e proteção da sua conta.</li>
        <li><b>Ligar voluntários e ONGs</b>: a ONG de uma vaga vê o nome e o WhatsApp de quem se inscreveu nela, para combinar a ação.</li>
        <li><b>Confirmar doações por Pix</b>: a ONG que recebeu vê o nome de quem doou, para encontrar o Pix no extrato do banco.</li>
        <li><b>Avisos</b> sobre as suas doações, inscrições e vagas novas no seu estado. Você pode desligar as notificações no seu perfil.</li>
      </ul>
      <p>
        <b>Não vendemos</b> seus dados, <b>não usamos</b> seus dados para
        publicidade e <b>não usamos</b> ferramentas de rastreamento ou de
        análise de comportamento.
      </p>

      <h2>4. O que fica público</h2>
      <ul>
        <li><b>Perfil das ONGs</b>: os dados da organização (incluindo CNPJ, endereço, WhatsApp e chave Pix) aparecem na página da ONG, para que as pessoas possam conhecer, contatar e doar.</li>
        <li><b>Selo Apoiador SETHO</b>, quando a conta tem o selo.</li>
        <li>
          <b>Nunca ficam públicos</b>: o CPF (nem a própria pessoa vê o número
          completo, só o final), a senha, o e-mail e o WhatsApp de voluntários
          e doadores (o WhatsApp aparece só para as ONGs das vagas em que a
          pessoa se inscreveu).
        </li>
      </ul>

      <h2>5. Com quem compartilhamos</h2>
      <p>Usamos alguns serviços para o SETHO funcionar. Cada um recebe só o necessário para a sua tarefa:</p>
      <ul>
        <li><b>Supabase</b>: banco de dados onde as informações ficam guardadas (servidor em São Paulo).</li>
        <li><b>Render</b>: servidor que executa o sistema (nos Estados Unidos).</li>
        <li><b>Vercel</b>: hospedagem das páginas do site.</li>
        <li><b>Google (Gemini)</b>: inteligência artificial que sugere textos. Recebe o texto que você pediu para melhorar e, no caso das ONGs, o nome, a causa e a cidade da organização.</li>
        <li><b>Google (login)</b>: se você escolher &quot;Entrar com Google&quot;, o Google confirma quem você é e nos envia o seu nome e e-mail. O Google fica sabendo que você entrou no SETHO.</li>
        <li><b>Gmail e Brevo</b>: envio de e-mails, como o código de recuperação de senha.</li>
        <li><b>Twilio e Meta (WhatsApp)</b>: envio do código de recuperação por SMS ou WhatsApp, quando essa opção estiver disponível e você a escolher. Recebem o número do celular e o código.</li>
        <li><b>ViaCEP</b>: ao digitar um CEP, o seu navegador consulta esse serviço público para preencher o endereço. Só o CEP é enviado.</li>
      </ul>
      <p>
        O <b>Apoia.se</b>, usado para apoiar a manutenção do SETHO, é um site
        externo com a sua própria política de privacidade. Também podemos
        compartilhar dados quando uma lei ou ordem judicial exigir.
      </p>

      <h2>6. Transferência para fora do Brasil</h2>
      <p>
        Alguns desses serviços (como Render, Vercel, Google, Twilio e Meta)
        processam dados em servidores fora do Brasil. Escolhemos empresas que
        adotam medidas de segurança e proteção de dados compatíveis com a LGPD.
      </p>

      <h2>7. Doações e pagamentos</h2>
      <p>
        O SETHO <b>não recebe, não guarda e não movimenta dinheiro</b>. Quando a
        ONG tem chave Pix, o pagamento vai direto da sua conta para a conta da
        ONG, pelo app do seu banco. O SETHO registra apenas os dados da doação
        (valor, data, ONG e campanha). Não temos acesso aos seus dados bancários.
      </p>

      <h2>8. O que fica guardado no seu navegador</h2>
      <p>
        Para manter você conectado, guardamos no seu navegador um código de
        acesso (token): no armazenamento local, se você marcar &quot;Lembrar de
        mim&quot;, ou só durante a sessão, se não marcar. Durante uma doação,
        também guardamos temporariamente o valor escolhido. Ao sair da conta,
        o código de acesso é apagado. Não usamos cookies de publicidade nem de
        rastreamento.
      </p>

      <h2>9. Por quanto tempo guardamos</h2>
      <ul>
        <li>Os dados da conta ficam guardados enquanto a conta existir.</li>
        <li>Códigos de recuperação de senha valem 15 minutos e só podem ser usados uma vez.</li>
        <li>
          Você pode excluir a sua conta a qualquer momento em{" "}
          <b>Perfil → Excluir minha conta</b>. Os seus dados pessoais são
          apagados na hora. As doações feitas continuam registradas sem
          identificar você, para que os valores arrecadados pelas ONGs
          continuem corretos.
        </li>
        <li>
          Se for uma conta de ONG, a organização sai do catálogo e os dados de
          contato, os textos e as imagens são apagados. O nome da ONG continua
          apenas no histórico de quem doou.
        </li>
      </ul>

      <h2>10. Como protegemos os seus dados</h2>
      <ul>
        <li>Senhas e códigos de recuperação guardados só em forma criptografada (hash).</li>
        <li>Conexão protegida (HTTPS) entre o seu navegador e o SETHO.</li>
        <li>Login com código de acesso (JWT); trocar a senha desconecta os outros aparelhos.</li>
        <li>Cada ONG só vê os próprios dados, e só a equipe do SETHO acessa a área de administração.</li>
        <li>Bloqueio temporário depois de várias senhas erradas.</li>
      </ul>
      <p>
        Nenhum sistema é 100% seguro. Se acontecer algum incidente que possa
        trazer risco a você, avisaremos as pessoas afetadas e as autoridades,
        como manda a LGPD.
      </p>

      <h2>11. Seus direitos</h2>
      <p>Pela LGPD (art. 18), você pode pedir a qualquer momento:</p>
      <ul>
        <li>a confirmação de que tratamos os seus dados e o acesso a eles;</li>
        <li>a correção de dados incompletos ou errados (muitos você mesmo corrige em &quot;Editar perfil&quot;);</li>
        <li>a exclusão dos seus dados e da sua conta (você mesmo pode fazer isso em &quot;Perfil → Excluir minha conta&quot;);</li>
        <li>informações sobre com quem compartilhamos os seus dados;</li>
        <li>a portabilidade dos seus dados para outro serviço;</li>
        <li>a revogação de um consentimento que você tenha dado.</li>
      </ul>
      <p>
        Para isso, escreva para{" "}
        <a href={`mailto:${EMAIL_CONTATO}`}>{EMAIL_CONTATO}</a>, usando o mesmo
        e-mail da sua conta. Respondemos o mais rápido possível. Você também
        pode procurar a Autoridade Nacional de Proteção de Dados (ANPD).
      </p>

      <h2>12. Crianças e adolescentes</h2>
      <p>
        O SETHO é destinado a maiores de 18 anos. Menores de idade só devem
        usar a plataforma com a autorização e o acompanhamento dos pais ou
        responsáveis.
      </p>

      <h2>13. Mudanças nesta política</h2>
      <p>
        Podemos atualizar esta política quando o SETHO mudar. A data no topo
        mostra a última atualização. Se a mudança for importante, avisaremos
        pelo próprio SETHO.
      </p>

      <p className="privacy-back">
        <Link href="/">← Voltar para o SETHO</Link>
      </p>
    </main>
  );
}
