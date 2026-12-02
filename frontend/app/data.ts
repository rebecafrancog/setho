import type {SethoDatabase} from './modelos/setho';
import {repository} from './servicos/repository';

export const categories = ['Educação', 'Crianças', 'Idosos', 'Animais', 'Saúde', 'Meio ambiente', 'Assistência social', 'Outras'];

export const seed: SethoDatabase = {
  orgs: [],
  needs: [],
  projects: [],
  opportunities: [],
  donations: [],
  registrations: [],
  accounts: [],
  session: null,
  notifications: [],
  favorites: [],
};

export {repository};
