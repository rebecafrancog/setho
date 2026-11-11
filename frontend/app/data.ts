import type {SethoDatabase} from './models/setho';
import {repository} from './services/repository';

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
