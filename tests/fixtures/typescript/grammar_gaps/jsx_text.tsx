/**
 * JSX text and attribute strings that contain a bare ampersand.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Component whose JSX text and attribute values contain bare ampersands. */
export function Notice(props: { owner: string }) {
  if (props.owner === "") {
    return <p>R&D</p>;
  }
  return (
    <section>
      <p>Saved notes & bug reports</p>
      <a href="/search?owner=me&sort=newest" title="Q&A">Search</a>
      <p>Tom & Jerry's house, ok? a && b & c</p>
    </section>
  );
}
