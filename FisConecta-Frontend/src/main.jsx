import { createRoot } from 'react-dom/client';
import { BrowserRouter, HashRouter } from 'react-router-dom';
import { App } from './App.jsx';
import './styles.css';

const usingHash = import.meta.env.VITE_DEMO_ONLY === 'true' || import.meta.env.VITE_HASH_ROUTER === 'true';
const Router = usingHash ? HashRouter : BrowserRouter;

createRoot(document.getElementById('root')).render(<Router><App /></Router>);
