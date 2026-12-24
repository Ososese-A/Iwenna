import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import Leads from "./screens/Leads";
import Login from "./screens/Login";
import Runs from "./screens/Runs";
import Settings from "./screens/Settings";
import { getToken, onLogOut } from "./utils/api_action";

export default function App() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()));

  useEffect(() => onLogOut(() => setLoggedIn(false)), []);

  if (!loggedIn) return <Login onDone={() => setLoggedIn(true)} />;

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/companies/:leadId?" element={<Leads key="company" kind="company" />} />
        <Route path="/tenders/:leadId?" element={<Leads key="tender" kind="tender" />} />
        <Route path="/runs" element={<Runs />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/companies" replace />} />
      </Route>
    </Routes>
  );
}
