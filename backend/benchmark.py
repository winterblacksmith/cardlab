from statistics import median
from time import perf_counter_ns
import platform
from app import native,poker
from app.blackjack import Table


def sample(fn,n):
    expected=fn()
    times=[]
    for _ in range(n):
        start=perf_counter_ns()
        result=fn()
        times.append((perf_counter_ns()-start)/1000)
        assert result==expected
    return median(times),sorted(times)[(99*n-1)//100]


if __name__=='__main__':
    print(platform.machine(),platform.system(),platform.python_version())
    v=Table('Ts Td 6s 4s'.split()).deal()
    args=('As Ah'.split(),'Kc 7d 4h 2s 9c'.split(),90,30)
    assert native.river(*args)==poker.river(*args)
    for name,fn,n in [('Python river',lambda:poker.river(*args),101),
                      ('C++ river',lambda:native.river(*args),2000),
                      ('C++ exact 16 v T',lambda:native.advise(v),2000)]:
        mid,tail=sample(fn,n)
        print(f'{name} n={n} median {mid:.2f} us p99 {tail:.2f} us',flush=True)
    trials=5_000_000
    baseline=native.advise(v,trials,1)
    for w in (1,2,4,8):
        def simulate():
            result=native.advise(v,trials,w)
            assert result==baseline
            return result
        mid,_=sample(simulate,5)
        print(f'{w} workers {trials/mid:.2f} million trials/s',flush=True)
