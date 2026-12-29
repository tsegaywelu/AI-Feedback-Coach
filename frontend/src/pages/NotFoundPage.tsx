import { Link } from "react-router";

import { usePageTitle } from "../components/usePageTitle";

export default function NotFoundPage() {
  usePageTitle("Page not found");
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Page not found</h1>
      <Link to="/" className="link">Go to the home page</Link>
    </div>
  );
}
