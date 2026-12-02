use strict;
use warnings;
use JSON::PP;
use mro;

# Each case gets distinct package names to keep inherited caches independent.
my $number = 0;
while (<STDIN>) {
    my $case = decode_json($_);
    my $prefix = 'Snapshot' . ++$number . '::';
    for my $name (sort keys %{$case->{classes}}) {
        no strict 'refs';
        @{$prefix . $name . '::ISA'} = map { $prefix . $_ } @{$case->{classes}{$name}};
    }
    my $order = eval { mro::get_linear_isa($prefix . $case->{target}, 'c3') };
    if (defined $order) {
        print encode_json([map { substr($_, length($prefix)) } @$order]), "\n";
    } elsif ($@ =~ /Inconsistent hierarchy/) {
        print "null\n";
    } else {
        die $@;
    }
}
