// A two-exhibit spike: can moving one original remove the authority to play a tape?
const recipients = ["Orla", "May", "Ivo"];
for (const first of recipients) {
  const route = { leader: first, ticket: "Orla" };
  const mayPlay = Object.values(route).every((name) => name === "Orla");
  console.log(
    JSON.stringify({
      route,
      mayPlay,
      title: mayPlay ? "The blue spool" : "The number without a spool",
    }),
  );
}
