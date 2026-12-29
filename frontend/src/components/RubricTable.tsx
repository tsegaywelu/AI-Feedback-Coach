import type { RubricCriterion } from "../api/types";

export default function RubricTable({ rubric }: { rubric: RubricCriterion[] }) {
  return (
    <table className="w-full text-left text-sm">
      <caption className="sr-only">Rubric criteria and points</caption>
      <thead className="border-b border-slate-200 text-slate-700">
        <tr>
          <th scope="col" className="py-2 pr-4 font-semibold">Criterion</th>
          <th scope="col" className="py-2 pr-4 font-semibold">What it means</th>
          <th scope="col" className="py-2 text-right font-semibold">Points</th>
        </tr>
      </thead>
      <tbody>
        {rubric.map((criterion) => (
          <tr key={criterion.name} className="border-b border-slate-100 last:border-0">
            <th scope="row" className="py-2 pr-4 font-medium">{criterion.name}</th>
            <td className="py-2 pr-4 text-slate-700">{criterion.description}</td>
            <td className="py-2 text-right">{criterion.max_score}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
