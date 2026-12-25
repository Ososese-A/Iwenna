import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import How_It_Works from "./screens/How_It_Works";
import Lead from "./screens/Lead";
import Leads from "./screens/Leads";
import Login from "./screens/Login";
import Settings from "./screens/Settings";
import Today from "./screens/Today";
import { getToken, onLogOut } from "./utils/api_action";

export default function App() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()));

  useEffect(() => onLogOut(() => setLoggedIn(false)), []);

  if (!loggedIn) return <Login onDone={() => setLoggedIn(true)} />;

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/today" element={<Today />} />
        <Route path="/companies" element={<Leads key="company" kind="company" />} />
        <Route path="/companies/:leadId" element={<Lead kind="company" />} />
        <Route path="/tenders" element={<Leads key="tender" kind="tender" />} />
        <Route path="/tenders/:leadId" element={<Lead kind="tender" />} />
        <Route path="/how-it-works" element={<How_It_Works />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/today" replace />} />
      </Route>
    </Routes>
  );
}
