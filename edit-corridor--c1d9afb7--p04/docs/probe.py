import itertools
import sys
print(sys.version)
words = ["".join(word) for n in range(6) for word in itertools.product("ab",repeat=n)]
print("word_count", len(words), "threshold_queries", len(words)**2 * 7)
n,k=7,2
for i in range(n+1):
    low,high=max(0,i-k),min(n,i+k)
    print("geometry",i,low,high,high-low+1)
