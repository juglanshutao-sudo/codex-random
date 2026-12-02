% 构造案例：已登记的货件默认放行或暂存，两项决定互斥。
F1: logged.
R2: release :- logged, not hold.
R3: hold :- logged, not release.
R4: dispatch :- release.
C5: :- hold, dispatch.
