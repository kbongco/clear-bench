import Home from "./Views/Home/Home";
import { Routes, Route } from "react-router-dom";
import LabTechContainer from "./Containers/LabTechContainer";
import AllSamplesContainer from "./Containers/AllSamplesContainer";
import SampleDetailsContainer from "./Containers/SampleDetailsContainer";
import SubmitSamplesContainer from "./Containers/SubmitSamplesContainer";
import SpecsViewContainer from "./Containers/SpecsViewContainer";
import WhatsNext from "./Views/WhatsNext";
import { useEffect } from "react";
import { useCurrentUserStore } from "./store/useCurrentUserStore";
import LoginContainer from "./Containers/LoginContainer";
import RequireAuth from "./Layout/NavBar/RequireAuth";
import AppLayout from "./Layout/NavBar/AppLayout";
import NotFound from "./Views/NotFound";
import RequireRole from "./Layout/NavBar/RequireRole";
import CertificateContainer from "./Containers/CertificateContainer";

function App() {
  const status = useCurrentUserStore((state) => state.status);
  const loadCurrentUser = useCurrentUserStore((state) => state.loadCurrentUser);

  useEffect(() => {
    loadCurrentUser();
  }, [loadCurrentUser]);

  if (status === "loading") return <p className="p-6">Loading…</p>;

  return (
    <Routes>
      <Route path="/login" element={<LoginContainer />} />
      <Route element={<AppLayout />}>
        <Route path="/whats-next" element={<WhatsNext />} />
        <Route path="*" element={<NotFound />} />
        <Route element={<RequireAuth />}>
          <Route path="/" element={<Home />} />
          <Route path="/samples/:id" element={<SampleDetailsContainer />} />
          <Route element={<RequireRole role="scientist" />}>
            <Route path="/submit-samples" element={<SubmitSamplesContainer />} />
          </Route>
          <Route element={<RequireRole role="labtech" />}>
            <Route path="/approve-samples" element={<LabTechContainer />} />
          </Route>
          <Route path="/view-samples" element={<AllSamplesContainer />} />
          <Route path="/specs" element={<SpecsViewContainer />} />
          <Route element={<RequireAuth />}>
            <Route path="/certificates/:id" element={<CertificateContainer />} />
          </Route>
        </Route>
      </Route>
    </Routes>
  );
}

export default App;
