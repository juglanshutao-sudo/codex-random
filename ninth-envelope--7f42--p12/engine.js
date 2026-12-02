// A dispatch list is the entire source of truth for custody and witness knowledge.
const Desk = (() => {
  const book = typeof module !== "undefined" ? require("./story.js") : Story;
  const { exhibits, witnesses, findings, replies } = book;
  function validRoute(route) {
    return (
      Array.isArray(route) &&
      route.length <= exhibits.length &&
      Array.from(route).every(
        (w) => typeof w === "string" && Object.hasOwn(witnesses, w),
      )
    );
  }
  function holdings(route, witness) {
    return exhibits
      .slice(0, route.length)
      .filter((_, index) => route[index] === witness)
      .map((item) => item.id);
  }
  function available(route) {
    return findings.filter((f) =>
      f.items.every((id) => holdings(route, f.witness).includes(id)),
    );
  }
  function send(route, recipient) {
    if (
      !validRoute(route) ||
      route.length >= exhibits.length ||
      typeof recipient !== "string" ||
      !Object.hasOwn(witnesses, recipient)
    )
      throw Error("This dispatch cannot be made.");
    return [...route, recipient];
  }
  function reply(route, index) {
    if (
      !validRoute(route) ||
      !Number.isInteger(index) ||
      index < 0 ||
      index >= route.length
    )
      throw Error("This letter has not arrived.");
    const history = route.slice(0, index + 1),
      item = exhibits[index],
      who = route[index];
    const discovery = available(history).find(
      (f) => f.witness === who && f.items.includes(item.id),
    );
    return {
      who,
      item: item.id,
      paragraphs: [
        ...replies[item.id][who],
        ...(discovery ? [discovery.discovery] : []),
      ],
      citations: discovery ? discovery.items : [item.id],
    };
  }
  function ending(route, choice) {
    if (!validRoute(route) || route.length !== exhibits.length)
      throw Error("The correspondence is unfinished.");
    const f = available(route).find((f) => f.id === choice);
    if (!f) throw Error("No witness can support that filing.");
    const last = route[3];
    const lastLines = {
      orla: "Orla's violet-smudged note came last. I've tucked it in beside the screwdriver.",
      may: "May's letter about the handwriting came last. The paper still smells faintly of the stockpot.",
      ivo: "Ivo's account of his stained thumb came last. I put it where nobody will mistake it for a signature.",
    };
    return {
      title: f.title,
      paragraphs: [lastLines[last], ...f.body],
      id: choice,
    };
  }
  function validFile(file) {
    return (
      !!file &&
      validRoute(file.route) &&
      (file.choice === null ||
        (file.route.length === exhibits.length &&
          available(file.route).some((f) => f.id === file.choice)))
    );
  }
  return { holdings, available, send, reply, ending, validRoute, validFile };
})();
if (typeof module !== "undefined") module.exports = Desk;
