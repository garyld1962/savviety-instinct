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
