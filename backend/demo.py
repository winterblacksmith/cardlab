from app.blackjack import Table, total, value
try:
    from app.native import river
    from app.advisor import analysis
except OSError:
    from app.poker import river
    analysis = lambda v: {}

if __name__ == '__main__':
    print("Hold'em river, As Ah on Kc 7d 4h 2s 9c, pot 90, call 30")
    for name,weights in [('Uniform',None),('Mostly sets',{('Ks','Kd'):9,('Qs','Qd'):1})]:
        print(name,river('As Ah'.split(),'Kc 7d 4h 2s 9c'.split(),90,30,weights))
    table = Table()
    while True:
        view = table.view()
        print('Chips',view['chips'],'Dealer',view['dealer'],'You',view['player'],total(view['player']))
        if view['moves']:
            for name,values in analysis(view).items():
                print(name, {k:round(x,4) for k,x in values.items()}, max(values,key=values.get))
            bust = sum(p for i,p in enumerate(view['probabilities'],1)
                       if sum(map(value,view['player']))+i>21)
            print(f'Bust on hit {bust:.2%}')
        elif view['state']=='settled':
            print('Net', view['net'])
        options = view['moves'] or (['deal'] if view['chips']>=1 else ['reset'])
        try:
            move = input('/'.join(options+['quit'])+' > ').strip().lower()
        except EOFError:
            break
        if move=='quit':
            break
        if move not in options:
            continue
        if move=='reset':
            table = Table()
        elif move=='deal':
            table.deal()
        else:
            table.act(move)
