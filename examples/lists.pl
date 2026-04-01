% List utilities
my_last([X], X).
my_last([_|T], X) :- my_last(T, X).

my_reverse([], []).
my_reverse([H|T], R) :- my_reverse(T, RT), append(RT, [H], R).

my_nth(0, [H|_], H) :- !.
my_nth(N, [_|T], X) :- N > 0, N1 is N - 1, my_nth(N1, T, X).

my_sum([], 0).
my_sum([H|T], S) :- my_sum(T, S1), S is H + S1.

my_max([X], X).
my_max([H|T], H) :- my_max(T, M), H >= M, !.
my_max([_|T], M) :- my_max(T, M).

% Try these queries:
%   ?- my_last([a, b, c], X).
%   ?- my_reverse([1, 2, 3, 4], X).
%   ?- my_nth(2, [a, b, c, d], X).
%   ?- my_sum([1, 2, 3, 4, 5], X).
%   ?- my_max([3, 1, 4, 1, 5, 9, 2, 6], X).
