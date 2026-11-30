export function Notice(props: { owner: string }) {
  if (props.owner === "") {
    return <p>R&D</p>;
  }
  return (
    <section>
      <p>Saved notes & bug reports</p>
      <p>Tom & Jerry's house, ok? a && b & c</p>
    </section>
  );
}
