window.ForkData = {
  specimens: [
    { id: 'fern', name: '羽状蕨', note: '三片羽状叶各有一条细轴，两侧排列着细密的裂片。' },
    { id: 'poppy', name: '罂粟花', note: '一朵杯形大花展开，茎两侧各有一个闭合花苞。' },
    { id: 'ginkgo', name: '银杏叶', note: '叶片从窄柄向外展开，细脉像扇骨一样散开。' },
    { id: 'clover', name: '三叶草', note: '每组的三片心形小叶从同一点展开，叶面有浅色弧纹。' },
    { id: 'grass', name: '有芒草穗', note: '三条穗上有细针状的芒，穗下是狭长的叶片。' },
    { id: 'cosmos', name: '波斯菊', note: '两朵大小不同的花各有独立的花心，左侧还画了一枚花苞。' },
    { id: 'acorn', name: '橡果', note: '一片宽大的裂叶旁垂着两枚橡果，各戴一个鳞纹小帽。' },
    { id: 'sprig', name: '狭叶果枝', note: '窄叶沿斜枝伸出，几枚小椭圆果实垂在叶间。' }
  ],
  traits: [
    { id: 'petal-or-fruit', label: '展开的花瓣或果实', detail: '看得见展开的花瓣，或单独成形的果实，就计为有。闭合花苞与细长草穗不计。' },
    { id: 'closed-bud', label: '闭合花苞', detail: '找枝梢上尚未展开、带苞纹的椭圆或水滴形花苞。垂在细果柄上的光面椭圆小果不计。' },
    { id: 'broad-blade', label: '宽阔叶面', detail: '找展开成扇形、心形或宽阔裂片的叶面。沿细轴排开的碎片不能合成一片宽叶。' },
    { id: 'fan-leaf', label: '扇形叶', detail: '至少一片叶从狭窄的叶柄向外扩成扇形，叶脉从柄端放射。' },
    { id: 'three-leaflets', label: '三小叶成组', detail: '看同一处柄端能否数到恰好三片独立小叶。带缺口的一片叶仍只计一片。' },
    { id: 'awned-spike', label: '带芒的穗', detail: '找沿一条细轴排列成穗的小粒，每粒伸出针状细线。' },
    { id: 'multiple-flowers', label: '多朵开放花', detail: '数展开的花心。至少两个分别被花瓣围住的花心才计为有。' },
    { id: 'fruit-cup', label: '果实有壳斗', detail: '果实的一端覆有带鳞纹的杯形小帽，这个部分叫壳斗。' },
    { id: 'narrow-entire-leaf', label: '狭长整缘叶', detail: '找又窄又长、叶缘连续平滑的完整叶片。线状叶裂或草穗上的芒不计。' }
  ],
  // Rows follow specimens. Columns follow traits.
  matrix: [
    [0, 0, 0, 0, 0, 0, 0, 0, 0],
    [1, 1, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 1, 1, 0, 0, 0, 0, 0],
    [0, 0, 1, 0, 1, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 1, 0, 0, 1],
    [1, 1, 0, 0, 0, 0, 1, 0, 0],
    [1, 0, 1, 0, 0, 0, 0, 1, 0],
    [1, 0, 0, 0, 0, 0, 0, 0, 1]
  ]
};
