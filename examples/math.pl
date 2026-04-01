% Factorial
factorial(0, 1) :- !.
factorial(N, F) :-
    N > 0,
    N1 is N - 1,
    factorial(N1, F1),
    F is N * F1.

% Fibonacci
fib(0, 0) :- !.
fib(1, 1) :- !.
fib(N, F) :-
    N > 1,
    N1 is N - 1,
    N2 is N - 2,
    fib(N1, F1),
    fib(N2, F2),
    F is F1 + F2.

% Max/Min
max(X, Y, X) :- X >= Y, !.
max(X, Y, Y).

min(X, Y, X) :- X =< Y, !.
min(X, Y, Y).

% Try these queries:
%   ?- factorial(10, X).
%   ?- fib(8, X).
%   ?- max(3, 7, X).
