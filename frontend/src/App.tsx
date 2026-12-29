import { Route, Routes } from "react-router";

import { HomeRedirect, RequireAuth } from "./auth/RequireAuth";
import Layout from "./components/Layout";
import InstructorAssignmentPage from "./pages/InstructorAssignmentPage";
import InstructorHomePage from "./pages/InstructorHomePage";
import LoginPage from "./pages/LoginPage";
import NotFoundPage from "./pages/NotFoundPage";
import StudentAssignmentPage from "./pages/StudentAssignmentPage";
import StudentAssignmentsPage from "./pages/StudentAssignmentsPage";
import SubmissionPage from "./pages/SubmissionPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      {/* Everything below needs a logged-in user and shares the header layout. */}
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<HomeRedirect />} />

        <Route path="assignments" element={<RequireAuth role="student"><StudentAssignmentsPage /></RequireAuth>} />
        <Route path="assignments/:id" element={<RequireAuth role="student"><StudentAssignmentPage /></RequireAuth>} />

        <Route path="instructor" element={<RequireAuth role="instructor"><InstructorHomePage /></RequireAuth>} />
        <Route
          path="instructor/assignments/:id"
          element={<RequireAuth role="instructor"><InstructorAssignmentPage /></RequireAuth>}
        />

        {/* Both roles: the API decides who may see which submission. */}
        <Route path="submissions/:id" element={<SubmissionPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
