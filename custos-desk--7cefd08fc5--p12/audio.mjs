export function sound(ctx, event, from, duration) {
  const oscillator = ctx.createOscillator(), gain = ctx.createGain();
  oscillator.type = 'triangle';
  oscillator.frequency.value = 440 * Math.pow(2, (event.midi - 69)/12);
  gain.gain.setValueAtTime(0, from);
  gain.gain.linearRampToValueAtTime(.16, from + .018);
  gain.gain.setValueAtTime(.16, from + duration*.78);
  gain.gain.exponentialRampToValueAtTime(.0001, from + duration*.96);
  oscillator.connect(gain).connect(ctx.destination);
  oscillator.start(from);
  oscillator.stop(from + duration);
  oscillator.onended = () => { oscillator.disconnect(); gain.disconnect(); };
  return oscillator;
}
