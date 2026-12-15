import { Routes, Route, Navigate } from "react-router-dom";

import { AppLayout } from "./components/layout/AppLayout";

import { PlaygroundPage } from "./pages/PlaygroundPage";
import { HistoryPage } from "./pages/HistoryPage";
import { LabPage } from "./pages/LabPage";

export default function App() {
  return (
    <Routes>

      {/* All pages share the same application layout. */}
      <Route element={<AppLayout />}>

        {/* Default playground route */}
        <Route index element={<PlaygroundPage />} />

        {/* Previous analysis history */}
        <Route
          path="history"
          element={<HistoryPage />}
        />

        {/* AI experimentation workspace */}
        <Route
          path="lab"
          element={<LabPage />}
        />

        {/* Redirect unknown routes to the playground. */}
        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

      </Route>
    </Routes>
  );
}