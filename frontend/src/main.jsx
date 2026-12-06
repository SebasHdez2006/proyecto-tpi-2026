/**
 * Punto de entrada del frontend (PWA del carné institucional UES).
 *
 * Orden de carga de estilos (importante):
 * 1. Bootstrap base — reset y grid.
 * 2. tokens.css — variables de diseño del proyecto (colores, espaciado, radios).
 * 3. fonts.css — Fuvers self-hosted (identidad tipográfica sin depender de CDN).
 * 4. bootstrap-theme.css — variables de Bootstrap mapeadas a los tokens.
 * 5. base.css — estilos base propios (body, utilidades, tema claro/oscuro).
 * 6. styles.css — estilos del componente App (shell, app bar, nav).
 * 7. views.css — estilos de las vistas.
 *
 * React.StrictMode está activado en desarrollo: monta efectos dos veces para
 * detectar efectos secundarios — hay que escribir efectos idempotentes.
 */
import React from 'react'
import ReactDOM from 'react-dom/client'
import 'bootstrap/dist/css/bootstrap.min.css'
import './styles/tokens.css'
import './styles/fonts.css'
import './styles/bootstrap-theme.css'
import './styles/base.css'
import './styles.css'
import './styles/views.css'
import App from './App.jsx'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
