# анализ заказов из моего журнала
# лаба 4, вариант 29
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv('orders.csv', encoding='utf-8-sig')
df['year'] = df['date'].str[:4]
df['month'] = df['date'].str[5:7].astype(int)

# производные показатели
df['price_per_kg'] = df['price'] / df['weight_kg']
df['margin'] = (df['price'] - df['cost']) / df['price'] * 100

print('всего заказов:', len(df))
print('средний чек:', round(df['price'].mean()))
print('средняя цена за кг:', round(df['price_per_kg'].mean()))
print('средняя маржа, %:', round(df['margin'].mean(), 1))

# гипотеза 1: вес торта и цена связаны (корреляция Пирсона)
r = df['weight_kg'].corr(df['price'])
print('корреляция вес-цена:', round(r, 3))

# средняя цена за кг по типу торта (нужно для калькулятора в боте)
df['type'] = 'бисквитный'
df.loc[df['filling'].str.contains('мусс', case=False), 'type'] = 'муссовый'
avg = df.groupby('type')['price_per_kg'].mean().round(0)
print('средняя цена за кг:')
print(avg)

plt.figure(figsize=(7, 5))
plt.scatter(df['weight_kg'], df['price'], color='tomato')
# линия тренда
k, b = __import__('numpy').polyfit(df['weight_kg'], df['price'], 1)
x = [df['weight_kg'].min(), df['weight_kg'].max()]
plt.plot(x, [k * v + b for v in x], color='gray', linestyle='--')
plt.title('Зависимость цены от веса торта')
plt.xlabel('вес, кг')
plt.ylabel('цена, руб')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('graph_weight_price.png', dpi=150)
plt.close()

# гипотеза 2: сезонность - летом заказов больше
by_month = df.groupby('month').size()
plt.figure(figsize=(7, 5))
plt.bar(by_month.index, by_month.values, color='skyblue')
plt.title('Количество заказов по месяцам')
plt.xlabel('месяц')
plt.ylabel('заказов')
plt.xticks(range(1, 13))
plt.grid(alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig('graph_months.png', dpi=150)
plt.close()

# гипотеза 3: средний чек растет от года к году
by_year = df.groupby('year')['price'].mean()
plt.figure(figsize=(7, 5))
plt.bar(by_year.index, by_year.values.round(0), color='lightgreen')
plt.title('Средний чек по годам')
plt.xlabel('год')
plt.ylabel('средний чек, руб')
plt.grid(alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig('graph_years.png', dpi=150)
plt.close()

print('графики сохранены')
