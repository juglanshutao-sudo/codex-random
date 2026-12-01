(() => {
  const campaign = [
    ['dawn','The Dawn Gate',4,'BY','BY','DAY'],
    ['passage','The Inner Passage',5,'TO','GO','OUT'],
    ['moon','The Moon Court',6,'SUN','SUN','MOON'],
    ['twins','The Twin Galleries',7,'TWO','TWO','FOUR'],
    ['star','The Star Chamber',8,'RAY','RAY','STAR'],
    ['tower','The Watchtower',9,'FORT','FORT','TOWER'],
    ['treasury','The Treasury',10,'SEND','MORE','MONEY']
  ].map(([id,title,base,a,b,sum]) => ({id,title,base,a,b,sum}));
  if (typeof module !== 'undefined') module.exports = campaign;
  else window.PalaceCampaign = campaign;
})();
