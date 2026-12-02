"""Text lessons derived from a certificate after full verification."""
from checker import evaluate, sequent_text, verify
from syntax import parse, show

RULE_LESSON = {
    'id': 'The focused formula appears on both sides. Whenever all assumptions hold, this conclusion holds.',
    'andL': 'An assumed conjunction supplies both of its operands as assumptions in one premise.',
    'andR': 'Each conjunct must follow. The two premises establish the operands separately with the same surrounding context.',
    'orL': 'Either disjunct might be the true assumption. Both cases must support the conclusion.',
    'orR': 'A disjunctive conclusion permits either operand to hold. Place both among the possible conclusions in one premise.',
    'impL': 'Use the assumed implication in two premises. First establish its antecedent among the possible conclusions. Then assume its consequent and recover the original conclusions.',
    'impR': 'To establish an implication, assume its antecedent and add its consequent to the possible conclusions.',
    'notL': 'An assumed negation moves its operand to the possible conclusions.',
    'notR': 'A negated conclusion moves its operand to the assumptions.',
}

TRUTH_REASON = {
    '!': 'negation reverses its operand',
    '&': 'conjunction requires both operands to be true',
    '|': 'disjunction requires at least one true operand',
    '->': 'implication is false exactly when its antecedent is true and consequent false',
}


def inspect(cert, address=None, expected=None):
    """Select verified proof context and its premises, or evaluate a witness subtree."""
    lines = []
    sought = address or '1'
    if not all(part in {'1', '2'} for part in sought.split('.')) or sought.split('.')[0] != '1':
        raise ValueError('use a node address such as 1 or 1.2.1')
    selected = []

    def collect(path, context, rule, focus):
        if path == sought or path.rpartition('.')[0] == sought:
            selected.append((path, sequent_text(context), rule, focus))

    verdict = verify(cert, expected, collect)
    if cert['kind'] == 'proof':
        if not selected:
            raise ValueError(f'proof has no step {sought}')
        path, sequent, rule, focus = selected[0]
        lines.extend([f'Step {path}   {sequent}', f'{rule} on {focus}', RULE_LESSON[rule]])
        for child, next_sequent, _, _ in selected[1:]:
            lines.append(f'  premise {child}   {next_sequent}')
    else:
        goal = parse(cert['formula'])
        local = goal
        for digit in sought.split('.')[1:]:
            which = int(digit)
            if which >= len(local):
                raise ValueError(f'formula has no subexpression {sought}')
            local = local[which]
        values = cert['assignment']
        lines.append('Assignment   ' + ', '.join(f'{n}={str(v).lower()}' for n, v in sorted(values.items())))

        def derive(node, path):
            for number, operand in enumerate(node[1:], 1):
                derive(operand, f'{path}.{number}')
            result = str(evaluate(node, values)).lower()
            description = TRUTH_REASON[node[0]] if len(node) > 1 else 'from assignment'
            lines.append(f'  {path:<9} {show(node)} = {result}   ({description})')

        derive(local, sought)
    return '\n'.join([verdict, *lines])
