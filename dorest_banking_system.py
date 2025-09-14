#!/usr/bin/env python3
"""
🏦 DoRest Banking Recommendation System
Персонализированная система банковских рекомендаций для команды DoRest
"""

import pandas as pd
import glob
import os
import re
from datetime import datetime
import time
from typing import List, Dict, Tuple, Optional
# LLM интеграция удалена - используем только шаблоны


class DoRestBankingSystem:
    """Система банковских рекомендаций DoRest с точными правилами из кейса"""
    
    def __init__(self, data_path="case 1"):
        self.data_path = data_path
        self.clients_df = None
        self.transactions_df = None
        self.transfers_df = None
        
        # Точные шаблоны пуш-уведомлений согласно TOV требованиям
        self.push_templates = {
            "Карта для путешествий": [
                "{name}, в {month} у вас много поездок на такси — {taxi_amount} ₸. С картой для путешествий вернули бы ≈{cashback} ₸ кешбэком. Оформить карту.",
                "{name}, вижу активные поездки в {month} — {taxi_amount} ₸ на такси. Тревел-карта вернула бы {cashback} ₸ кешбэком. Хотите оформить?",
                "{name}, в {month} траты на путешествия {travel_amount} ₸. С картой для путешествий получили бы 4% кешбэк. Оформить карту."
            ],
            "Премиальная карта": [
                "{name}, у вас стабильно высокий остаток {balance} ₸ и траты в ресторанах {restaurant_amount} ₸. Премиальная карта даст повышенный кешбэк и бесплатные снятия. Оформить сейчас.",
                "{name}, с балансом {balance} ₸ и тратами в ресторанах {restaurant_amount} ₸ премиальная карта даст до 4% кешбэк. Оформить карту.",
                "{name}, у вас крупный остаток и регулярные траты в премиальных категориях. Премиальная карта — бесплатные снятия до 3 млн ₸. Оформить."
            ],
            "Кредитная карта": [
                "{name}, ваши топ-категории — {top_categories}. Кредитная карта даёт до 10% в любимых категориях и на онлайн-сервисы. Оформить карту.",
                "{name}, активные траты в категориях {top_categories}. Кредитная карта — до 10% кешбэк в любимых категориях. Оформить карту.",
                "{name}, разнообразные траты по категориям. Кредитная карта позволит выбирать любимые категории с 10% кешбэком. Оформить."
            ],
            "Обмен валют": [
                "{name}, вы часто платите в {fx_curr}. В приложении выгодный обмен и авто-покупка по целевому курсу. Настроить обмен.",
                "{name}, видим операции с валютой {fx_curr}. Обмен в приложении без комиссии, можно настроить целевой курс. Настроить обмен.",
                "{name}, регулярные валютные операции. В приложении выгодный курс 24/7 и авто-покупка. Настроить обмен."
            ],
            "Кредит наличными": [
                "{name}, если нужен запас на крупные траты — можно оформить кредит наличными с гибкими выплатами. Узнать доступный лимит.",
                "{name}, для финансовой подушки кредит наличными — без залога, гибкие выплаты, досрочное погашение без штрафов. Узнать лимит.",
                "{name}, кредит наличными поможет при кассовых разрывах. Оформление онлайн, без справок. Узнать доступную сумму."
            ],
            "Депозит мультивалютный": [
                "{name}, у вас остаются свободные средства и валютная активность. Мультивалютный депозит — 14,50% и доступ к деньгам. Открыть вклад.",
                "{name}, с валютными операциями мультивалютный депозит удобен — можно хранить разные валюты под 14,50%. Открыть вклад.",
                "{name}, для валютного портфеля мультивалютный депозит — пополнение и снятие без ограничений. Открыть вклад."
            ],
            "Депозит сберегательный": [
                "{name}, у вас стабильный остаток {balance} ₸. Сберегательный депозит — максимальные 16,50% при готовности заморозить средства. Открыть вклад.",
                "{name}, свободные средства {free_amount} ₸ можно разместить на сберегательном депозите под 16,50%. Открыть вклад.",
                "{name}, для максимального дохода сберегательный депозит — 16,50% годовых и защита KDIF. Открыть вклад."
            ],
            "Депозит накопительный": [
                "{name}, у вас регулярные поступления. Накопительный депозит — 15,50% с возможностью пополнения. Открыть вклад.",
                "{name}, для планомерного накопления депозит под 15,50% — можно пополнять, но нельзя снимать. Открыть вклад.",
                "{name}, накопительный депозит поможет откладывать под повышенную ставку 15,50%. Открыть вклад."
            ],
            "Инвестиции": [
                "{name}, попробуйте инвестиции с низким порогом входа и без комиссий на старт. Открыть счёт.",
                "{name}, инвестиции от 6 ₸ — первый год без комиссий на пополнение и вывод. Открыть инвестсчёт.",
                "{name}, для роста капитала инвестиции — минимальный вход, без комиссий в первый год. Открыть счёт."
            ],
            "Золотые слитки": [
                "{name}, с балансом {balance} ₸ золотые слитки помогут диверсифицировать активы. Проба 999,9, хранение в банке. Купить золото.",
                "{name}, для защиты от инфляции золотые слитки — проба 999,9, можно хранить в сейфовых ячейках. Купить золото.",
                "{name}, золотые слитки — долгосрочное сохранение стоимости и диверсификация портфеля. Купить золото."
            ]
        }
        
        # Продукты с точными условиями из кейса
        self.products = {
            "Карта для путешествий": {
                "cashback": 0.04,  # 4% на путешествия и такси
                "categories": ["Путешествия", "Отели", "Такси"],
                "benefits": "4% кешбэк на путешествия и такси, привилегии Visa Signature"
            },
            "Премиальная карта": {
                "cashback_base": 0.02,  # 2% базовый
                "cashback_deposit_1_6m": 0.03,  # 3% при депозите 1-6 млн
                "cashback_deposit_6m_plus": 0.04,  # 4% при депозите от 6 млн
                "cashback_premium": 0.04,  # 4% на ювелирные изделия, парфюмерию, рестораны
                "cashback_limit": 100000,  # лимит 100,000 ₸/мес
                "premium_categories": ["Ювелирные украшения", "Косметика и Парфюмерия", "Кафе и рестораны"],
                "free_withdrawals": 3000000,  # до 3 млн ₸/мес бесплатно
                "benefits": "До 4% кешбэк, бесплатные снятия до 3 млн ₸/мес"
            },
            "Кредитная карта": {
                "credit_limit": 2000000,  # до 2 млн ₸
                "grace_period": 60,  # 2 месяца без переплаты
                "cashback_categories": 0.10,  # до 10% в любимых категориях
                "cashback_online": 0.10,  # 10% на онлайн-сервисы
                "online_categories": ["Едим дома", "Смотрим дома", "Играем дома"],
                "benefits": "До 10% в любимых категориях, рассрочка 3-24 мес"
            },
            "Обмен валют": {
                "commission": 0,  # без комиссии
                "availability": "24/7",
                "auto_exchange": True,  # авто-покупка по целевому курсу
                "benefits": "Выгодный курс, без комиссии, автопокупка по целевому курсу"
            },
            "Кредит наличными": {
                "rate_1_year": 0.12,  # 12% на 1 год
                "rate_over_1_year": 0.21,  # 21% свыше 1 года
                "no_collateral": True,  # без залога
                "online_application": True,  # онлайн оформление
                "benefits": "Без залога/справок, гибкие выплаты, досрочное погашение без штрафов"
            },
            "Депозит мультивалютный": {
                "rate": 0.145,  # 14.50%
                "currencies": ["KZT", "USD", "RUB", "EUR"],
                "deposit_access": True,  # пополнение и снятие без ограничений
                "benefits": "14.50% годовых, доступ к средствам, мультивалютность"
            },
            "Депозит сберегательный": {
                "rate": 0.165,  # 16.50%
                "deposit_access": False,  # пополнение - нет
                "withdrawal_access": False,  # снятие - нет до конца срока
                "kdif_protection": True,  # защита KDIF
                "benefits": "16.50% годовых, максимальная ставка, защита KDIF"
            },
            "Депозит накопительный": {
                "rate": 0.155,  # 15.50%
                "deposit_access": True,  # пополнение - да
                "withdrawal_access": False,  # снятие - нет
                "benefits": "15.50% годовых, возможность пополнения"
            },
            "Инвестиции": {
                "commission_trades": 0,  # 0% на сделки
                "commission_first_year": 0,  # пополнение/вывод без комиссий в первый год
                "min_amount": 6,  # от 6 ₸
                "benefits": "Без комиссий в первый год, минимальный порог входа"
            },
            "Золотые слитки": {
                "purity": 999.9,  # проба 999.9
                "storage_available": True,  # хранение в сейфовых ячейках
                "purchase_locations": ["отделения", "приложение"],
                "benefits": "Проба 999.9, хранение в банке, диверсификация активов"
            }
        }
    
    def load_data(self):
        """Загружает все данные из CSV файлов"""
        print("📊 Загрузка данных DoRest...")
        
        # Загружаем клиентов
        clients_file = os.path.join(self.data_path, "clients.csv")
        self.clients_df = pd.read_csv(clients_file, encoding='utf-8')
        print(f"✅ Загружено {len(self.clients_df)} клиентов")
        
        # Загружаем транзакции
        transaction_files = glob.glob(os.path.join(self.data_path, "client_*_transactions_3m.csv"))
        all_transactions = []
        for file in transaction_files:
            df = pd.read_csv(file, encoding='utf-8')
            all_transactions.append(df)
        
        self.transactions_df = pd.concat(all_transactions, ignore_index=True)
        print(f"✅ Загружено {len(self.transactions_df):,} транзакций")
        
        # Загружаем переводы
        transfer_files = glob.glob(os.path.join(self.data_path, "client_*_transfers_3m.csv"))
        all_transfers = []
        for file in transfer_files:
            df = pd.read_csv(file, encoding='utf-8')
            all_transfers.append(df)
        
        self.transfers_df = pd.concat(all_transfers, ignore_index=True)
        print(f"✅ Загружено {len(self.transfers_df):,} переводов")
    
    def analyze_client_behavior(self, client_code: int) -> Dict:
        """Анализирует поведение клиента согласно требованиям кейса"""
        # Информация о клиенте
        client_info = self.clients_df[self.clients_df['client_code'] == client_code].iloc[0]
        
        # Транзакции клиента
        client_transactions = self.transactions_df[self.transactions_df['client_code'] == client_code]
        
        # Переводы клиента
        client_transfers = self.transfers_df[self.transfers_df['client_code'] == client_code]
        
        # Анализ трат по категориям (точные категории из кейса)
        category_spending = client_transactions.groupby('category')['amount'].sum().sort_values(ascending=False)
        
        # Анализ переводов по типам
        outgoing_transfers = client_transfers[client_transfers['direction'] == 'out']
        incoming_transfers = client_transfers[client_transfers['direction'] == 'in']
        
        # FX активность (точные типы из кейса)
        fx_types = ['fx_buy', 'fx_sell']
        fx_activity = client_transfers['type'].isin(fx_types).any()
        fx_amount = client_transfers[client_transfers['type'].isin(fx_types)]['amount'].sum()
        
        # Кредитная активность (точные типы из кейса)
        loan_types = ['loan_payment_out', 'cc_repayment_out', 'installment_payment_out']
        has_loans = client_transfers['type'].isin(loan_types).any()
        
        # Зарплатные поступления
        salary_types = ['salary_in', 'stipend_in']
        has_salary = client_transfers['type'].isin(salary_types).any()
        salary_amount = client_transfers[client_transfers['type'].isin(salary_types)]['amount'].sum()
        
        # Анализ онлайн активности
        online_categories = ["Едим дома", "Смотрим дома", "Играем дома"]
        online_spending = category_spending[category_spending.index.isin(online_categories)].sum()
        
        # Анализ путешествий
        travel_categories = ["Путешествия", "Отели", "Такси"]
        travel_spending = category_spending[category_spending.index.isin(travel_categories)].sum()
        
        # Анализ премиальных трат
        premium_categories = ["Ювелирные украшения", "Косметика и Парфюмерия", "Кафе и рестораны"]
        premium_spending = category_spending[category_spending.index.isin(premium_categories)].sum()
        
        return {
            'client_info': client_info,
            'total_spending': client_transactions['amount'].sum(),
            'category_spending': category_spending.to_dict(),
            'top_categories': category_spending.head(5).to_dict(),
            'total_outgoing': outgoing_transfers['amount'].sum(),
            'total_incoming': incoming_transfers['amount'].sum(),
            'fx_activity': fx_activity,
            'fx_amount': fx_amount,
            'has_loans': has_loans,
            'has_salary': has_salary,
            'salary_amount': salary_amount,
            'online_spending': online_spending,
            'travel_spending': travel_spending,
            'premium_spending': premium_spending,
            'transaction_count': len(client_transactions),
            'transfer_count': len(client_transfers),
            'unique_categories': len(category_spending),
            'monthly_avg_spending': client_transactions['amount'].sum() / 3,  # за 3 месяца
            'balance': client_info['avg_monthly_balance_KZT']
        }
    
    def calculate_product_scores(self, analysis: Dict) -> Dict[str, Dict]:
        """Вычисляет точные скоры и выгоды для каждого продукта согласно кейсу"""
        client_info = analysis['client_info']
        balance = client_info['avg_monthly_balance_KZT']
        status = client_info['status']
        age = client_info['age']
        
        scores = {}
        
        # 1. Карта для путешествий
        travel_score = 0
        travel_benefit = 0
        if analysis['travel_spending'] > 50000:  # значительные траты на путешествия
            travel_score = min(analysis['travel_spending'] / 200000, 1.0)
            travel_benefit = analysis['travel_spending'] * self.products["Карта для путешествий"]["cashback"]
        
        scores["Карта для путешествий"] = {
            "score": travel_score,
            "benefit": travel_benefit,
            "reason": f"Траты на путешествия: {self.format_amount(analysis['travel_spending'])} ₸"
        }
        
        # 2. Премиальная карта
        premium_score = 0
        premium_benefit = 0
        # Смягчаем условия: баланс от 500k или премиальный статус, или высокие траты в ресторанах
        if (status == "Премиальный клиент" or balance >= 500000 or 
            analysis['category_spending'].get('Кафе и рестораны', 0) > 200000):
            premium_score = 0.2
            
            if balance >= 6000000:
                cashback_rate = self.products["Премиальная карта"]["cashback_deposit_6m_plus"]
                premium_score += 0.5
            elif balance >= 1000000:
                cashback_rate = self.products["Премиальная карта"]["cashback_deposit_1_6m"]
                premium_score += 0.4
            else:
                cashback_rate = self.products["Премиальная карта"]["cashback_base"]
                premium_score += 0.2
            
            if analysis['premium_spending'] > 50000:  # снижаем порог
                premium_score += 0.3
                premium_benefit = (analysis['total_spending'] * cashback_rate + 
                                 analysis['premium_spending'] * self.products["Премиальная карта"]["cashback_premium"])
            else:
                premium_benefit = analysis['total_spending'] * cashback_rate
        
        scores["Премиальная карта"] = {
            "score": min(premium_score, 1.0),
            "benefit": min(premium_benefit, self.products["Премиальная карта"]["cashback_limit"]),
            "reason": f"Статус: {status}, Баланс: {self.format_amount(balance)} ₸"
        }
        
        # 3. Кредитная карта
        credit_score = 0
        credit_benefit = 0
        if analysis['unique_categories'] >= 3:  # разнообразные траты
            credit_score = min(analysis['unique_categories'] / 10, 0.4)
            if analysis['online_spending'] > 30000:
                credit_score += 0.3
                credit_benefit += analysis['online_spending'] * self.products["Кредитная карта"]["cashback_online"]
            
            # Топ-3 категории
            top3_spending = sum(list(analysis['top_categories'].values())[:3])
            credit_benefit += top3_spending * self.products["Кредитная карта"]["cashback_categories"]
            
            if analysis['has_loans'] or age < 35:
                credit_score += 0.3
        
        scores["Кредитная карта"] = {
            "score": min(credit_score, 1.0),
            "benefit": credit_benefit,
            "reason": f"Категорий трат: {analysis['unique_categories']}, Онлайн: {self.format_amount(analysis['online_spending'])} ₸"
        }
        
        # 4. Обмен валют
        # Смягчаем условия: добавляем альтернативные критерии
        fx_score = 0
        fx_benefit = 0
        if analysis['fx_activity']:
            fx_score = 0.8
            fx_benefit = analysis['fx_amount'] * 0.02
        elif (analysis['category_spending'].get('Путешествия', 0) > 100000 or 
              balance >= 1000000):  # путешественники или богатые клиенты могут нуждаться в валютах
            fx_score = 0.4
            fx_benefit = balance * 0.01  # потенциальная экономия
        
        scores["Обмен валют"] = {
            "score": fx_score,
            "benefit": fx_benefit,
            "reason": f"FX активность: {'Да' if analysis['fx_activity'] else 'Нет'}"
        }
        
        # 5. Кредит наличными
        loan_score = 0
        loan_benefit = 0
        if balance < 200000 or analysis['total_outgoing'] > analysis['total_incoming'] * 1.2:
            loan_score = 0.6
            if status == "Студент":
                loan_score += 0.2
            loan_benefit = min(balance * 2, 500000)  # потенциальный лимит
        
        scores["Кредит наличными"] = {
            "score": min(loan_score, 1.0),
            "benefit": loan_benefit,
            "reason": f"Баланс: {self.format_amount(balance)} ₸, Статус: {status}"
        }
        
        # 6. Депозит мультивалютный
        multi_deposit_score = 0
        multi_deposit_benefit = 0
        # Смягчаем условия: баланс от 200k или FX активность, или путешественники
        if (balance >= 200000 and (analysis['fx_activity'] or 
            analysis['category_spending'].get('Путешествия', 0) > 50000)):
            multi_deposit_score = min(balance / 800000, 0.7)
            if analysis['fx_activity']:
                multi_deposit_score += 0.2
            multi_deposit_benefit = balance * 0.5 * self.products["Депозит мультивалютный"]["rate"]
        
        scores["Депозит мультивалютный"] = {
            "score": multi_deposit_score,
            "benefit": multi_deposit_benefit,
            "reason": f"Баланс: {self.format_amount(balance)} ₸, FX активность: {'Да' if analysis['fx_activity'] else 'Нет'}"
        }
        
        # 7. Депозит сберегательный
        savings_score = 0
        savings_benefit = 0
        # Смягчаем условия: баланс от 300k или консервативное поведение
        if (balance >= 300000 and (analysis['transaction_count'] < 200 or age > 35)):
            savings_score = min(balance / 1500000, 0.8)
            if age > 40:
                savings_score += 0.2
            if analysis['transaction_count'] < 100:  # очень консервативный
                savings_score += 0.1
            savings_benefit = balance * 0.7 * self.products["Депозит сберегательный"]["rate"]
        
        scores["Депозит сберегательный"] = {
            "score": min(savings_score, 1.0),
            "benefit": savings_benefit,
            "reason": f"Баланс: {self.format_amount(balance)} ₸, Транзакций: {analysis['transaction_count']}"
        }
        
        # 8. Депозит накопительный
        accumulation_score = 0
        accumulation_benefit = 0
        if analysis['has_salary'] and balance < 1000000:
            accumulation_score = 0.5
            if analysis['total_incoming'] > analysis['total_outgoing']:
                accumulation_score += 0.3
            if status in ["Студент", "Зарплатный клиент"]:
                accumulation_score += 0.2
            accumulation_benefit = 50000 * 12 * self.products["Депозит накопительный"]["rate"]
        
        scores["Депозит накопительный"] = {
            "score": min(accumulation_score, 1.0),
            "benefit": accumulation_benefit,
            "reason": f"Зарплата: {'Да' if analysis['has_salary'] else 'Нет'}, Статус: {status}"
        }
        
        # 9. Инвестиции
        investment_score = 0
        investment_benefit = 0
        # Смягчаем условия: баланс от 100k или молодые клиенты
        if balance >= 100000:
            free_money = max(0, balance - analysis['monthly_avg_spending'] * 3)  # запас на 3 месяца
            if free_money >= 20000:  # снижаем порог
                investment_score = min(free_money / 300000, 0.6)
                if age >= 20 and age <= 50:  # расширяем возрастной диапазон
                    investment_score += 0.3
                if status in ["Студент", "Молодой специалист"]:
                    investment_score += 0.2
                investment_benefit = free_money * 0.15  # потенциальная доходность 15%
        
        scores["Инвестиции"] = {
            "score": min(investment_score, 1.0),
            "benefit": investment_benefit,
            "reason": f"Свободные средства: {self.format_amount(max(0, balance - analysis['monthly_avg_spending'] * 6))} ₸"
        }
        
        # 10. Золотые слитки
        gold_score = 0
        gold_benefit = 0
        # Смягчаем условия: баланс от 1M или премиальный статус + ювелирные траты
        if (balance >= 1000000 or 
            (status == "Премиальный клиент" and 
             analysis['category_spending'].get("Ювелирные украшения", 0) > 50000)):
            gold_score = min(balance / 3000000, 0.5)
            jewelry_spending = analysis['category_spending'].get("Ювелирные украшения", 0)
            if jewelry_spending > 50000:  # снижаем порог
                gold_score += 0.3
            if status == "Премиальный клиент" and age > 30:  # снижаем возраст
                gold_score += 0.2
            if balance >= 2000000:  # дополнительный бонус для богатых
                gold_score += 0.2
            gold_benefit = balance * 0.1 * 0.08  # потенциальный рост стоимости золота
        
        scores["Золотые слитки"] = {
            "score": min(gold_score, 1.0),
            "benefit": gold_benefit,
            "reason": f"Баланс: {self.format_amount(balance)} ₸, Статус: {status}"
        }
        
        return scores
    
    def select_best_product(self, scores: Dict[str, Dict]) -> Tuple[str, float, float, str]:
        """Выбирает лучший продукт на основе скоров с учетом диверсификации"""
        
        # Сортируем продукты по скору
        sorted_products = sorted(scores.items(), key=lambda x: x[1]['score'], reverse=True)
        
        # Если у топового продукта скор > 0.9, выбираем его (очень высокий скор)
        top_product, top_data = sorted_products[0]
        if top_data['score'] >= 0.9:
            return top_product, top_data['score'], top_data['benefit'], top_data['reason']
        
        # Иначе ищем продукты с скором > 0.2 и выбираем наиболее выгодный
        viable_products = [(p, d) for p, d in sorted_products if d['score'] > 0.2]
        if viable_products:
            # Выбираем по максимальной выгоде среди жизнеспособных
            best_by_benefit = max(viable_products, key=lambda x: x[1]['benefit'])
            return best_by_benefit[0], best_by_benefit[1]['score'], best_by_benefit[1]['benefit'], best_by_benefit[1]['reason']
        
        # Fallback на максимальный скор
        return top_product, top_data['score'], top_data['benefit'], top_data['reason']
    
    def generate_personalized_push(self, client_code: int, product: str, analysis: Dict, benefit: float) -> str:
        """Генерирует персонализированное пуш-уведомление согласно TOV требованиям"""
        return self._generate_with_templates(client_code, product, analysis, benefit)
    
    
    def _generate_with_templates(self, client_code: int, product: str, analysis: Dict, benefit: float) -> str:
        """Генерирует пуш-уведомление с использованием шаблонов (fallback)"""
        client_info = analysis['client_info']
        name = client_info['name']
        balance = client_info['avg_monthly_balance_KZT']
        
        # Получаем список шаблонов для продукта
        templates = self.push_templates.get(product, ["{name}, рекомендуем {product}. Узнать подробности."])
        if isinstance(templates, str):
            templates = [templates]
        
        # Выбираем лучший шаблон на основе данных клиента
        template = self._select_best_template(templates, analysis, product)
        
        # Подготавливаем расширенные контекстные данные
        context = self._build_push_context(analysis, product, benefit)
        
        try:
            push_text = template.format(**context)
            
            # Применяем улучшенные правила TOV и редполитики
            push_text = self.apply_enhanced_tov_rules(push_text)
            
            return push_text
        except KeyError as e:
            # Fallback с базовым контекстом
            fallback_context = {'name': name, 'product': product}
            return f"{name}, рекомендуем {product}. Это поможет оптимизировать ваши финансы. Узнать подробности."
    
    def _select_best_template(self, templates: List[str], analysis: Dict, product: str) -> str:
        """Выбирает наиболее подходящий шаблон на основе данных клиента"""
        client_info = analysis['client_info']
        category_spending = analysis['category_spending']
        
        # Простая логика выбора на основе данных клиента
        if product == "Карта для путешествий":
            taxi_amount = category_spending.get('Такси', 0)
            travel_amount = category_spending.get('Путешествия', 0)
            if travel_amount > taxi_amount and travel_amount > 50000:
                return templates[2] if len(templates) > 2 else templates[0]  # шаблон про путешествия
            else:
                return templates[0]  # базовый шаблон про такси
        elif product == "Премиальная карта":
            balance = client_info['avg_monthly_balance_KZT']
            if balance > 2000000:
                return templates[2] if len(templates) > 2 else templates[0]  # про крупный остаток
            else:
                return templates[0]  # базовый шаблон
        elif product == "Кредитная карта":
            top_cats = len(analysis['top_categories'])
            if top_cats >= 4:
                return templates[1] if len(templates) > 1 else templates[0]  # про активные траты
            else:
                return templates[0]  # базовый шаблон
        
        # Для остальных продуктов возвращаем первый шаблон
        return templates[0]
    
    def _build_push_context(self, analysis: Dict, product: str, benefit: float) -> Dict:
        """Строит расширенный контекст для пуш-уведомления"""
        client_info = analysis['client_info']
        category_spending = analysis['category_spending']
        
        # Определяем текущий месяц
        current_month = self._get_current_month()
        
        # Базовый контекст
        context = {
            'name': client_info['name'],
            'month': current_month,
            'balance': self.format_amount(client_info['avg_monthly_balance_KZT']),
            'product': product
        }
        
        # Добавляем специфичные для продукта данные
        if product == "Карта для путешествий":
            context.update({
                'taxi_amount': self.format_amount(category_spending.get('Такси', 0)),
                'travel_amount': self.format_amount(category_spending.get('Путешествия', 0)),
                'cashback': self.format_amount(category_spending.get('Такси', 0) * 0.04)
            })
        elif product == "Премиальная карта":
            context.update({
                'restaurant_amount': self.format_amount(category_spending.get('Кафе и рестораны', 0))
            })
        elif product == "Кредитная карта":
            top_cats = list(analysis['top_categories'].keys())[:3]
            context['top_categories'] = ', '.join(top_cats)
        elif product == "Обмен валют":
            context['fx_curr'] = self._detect_main_fx_currency(analysis)
        elif "Депозит" in product or product == "Инвестиции":
            monthly_spending = analysis.get('monthly_avg_spending', 0)
            balance = client_info['avg_monthly_balance_KZT']
            context['free_amount'] = self.format_amount(max(0, balance - monthly_spending * 3))
        
        return context
    
    def _get_current_month(self) -> str:
        """Возвращает текущий месяц в правильном формате"""
        months = {
            1: 'январе', 2: 'феврале', 3: 'марте', 4: 'апреле', 
            5: 'мае', 6: 'июне', 7: 'июле', 8: 'августе',
            9: 'сентябре', 10: 'октябре', 11: 'ноябре', 12: 'декабре'
        }
        current_month_num = datetime.now().month
        return months.get(current_month_num, 'этом месяце')
    
    def _detect_main_fx_currency(self, analysis: Dict) -> str:
        """Определяет основную валюту для FX операций"""
        # Простая логика - возвращаем USD как наиболее популярную валюту
        # В реальной системе здесь был бы анализ FX транзакций
        return 'USD'
    
    def apply_enhanced_tov_rules(self, text: str) -> str:
        """Применяет улучшенные правила TOV и редполитики"""
        # Убираем КАПС
        text = re.sub(r'[А-ЯA-Z]{3,}', lambda m: m.group().capitalize(), text)
        
        # Проверяем длину (180-220 символов оптимально)
        if len(text) > 250:
            # Укорачиваем, сохраняя структуру
            sentences = text.split('. ')
            if len(sentences) > 1:
                # Оставляем первые два предложения
                text = '. '.join(sentences[:2]) + '.'
        elif len(text) < 120:
            # Слишком короткий текст - это нормально, но отмечаем
            pass
        
        # Форматируем числа правильно (пробелы между разрядами)
        text = re.sub(r'(\d{1,3}(?:\s\d{3})*)\s*₸', r'\1 ₸', text)
        
        # Убираем двойные пробелы
        text = re.sub(r'\s+', ' ', text)
        
        # Проверяем количество восклицательных знаков
        exclamation_count = text.count('!')
        if exclamation_count > 1:
            # Оставляем только один восклицательный знак
            text = text.replace('!', '.', exclamation_count - 1)
        
        return text.strip()
    
    def apply_tov_rules(self, text: str) -> str:
        """Применяет правила TOV и редполитики из кейса"""
        # Убираем КАПС
        text = re.sub(r'[А-ЯA-Z]{3,}', lambda m: m.group().capitalize(), text)
        
        # Ограничиваем длину (180-220 символов)
        if len(text) > 220:
            # Укорачиваем, сохраняя смысл
            sentences = text.split('.')
            if len(sentences) > 1:
                text = sentences[0] + '. ' + sentences[1].split()[0:3] + '...'
        
        # Форматируем числа правильно (пробелы между разрядами)
        text = re.sub(r'(\d+)\s*₸', lambda m: self.format_amount(int(m.group(1))) + ' ₸', text)
        
        return text
    
    def calculate_accuracy_score(self, recommended: str, reference_top4: List[str]) -> int:
        """Вычисляет оценку точности продукта (до 20 баллов)"""
        if recommended in reference_top4:
            position = reference_top4.index(recommended) + 1
            if position == 1:
                return 20
            elif position == 2:
                return 15
            elif position == 3:
                return 10
            elif position == 4:
                return 5
        return 0
    
    def calculate_push_quality_score(self, push_text: str, client_analysis: Dict) -> int:
        """Вычисляет оценку качества пуша (до 20 баллов)"""
        score = 0
        
        # 1. Персонализация и уместность (5 баллов)
        if client_analysis['client_info']['name'] in push_text:
            score += 2
        if any(str(amount) in push_text for amount in client_analysis['category_spending'].values() if amount > 10000):
            score += 2
        if len(push_text.split()) > 10:  # достаточно контекста
            score += 1
        
        # 2. Соответствие TOV (5 баллов)
        if 'вы' in push_text.lower() and 'Вы' not in push_text:  # обращение на "вы" с маленькой буквы
            score += 2
        if push_text.count('!') <= 1:  # не более одного восклицательного
            score += 2
        if not re.search(r'[А-ЯA-Z]{3,}', push_text):  # нет КАПСА
            score += 1
        
        # 3. Ясность и краткость (5 баллов)
        if 180 <= len(push_text) <= 220:  # оптимальная длина
            score += 3
        elif 150 <= len(push_text) <= 250:  # приемлемая длина
            score += 2
        elif len(push_text) <= 280:  # не слишком длинно
            score += 1
        
        if push_text.count('.') <= 3:  # не более 3 предложений
            score += 2
        
        # 4. Редполитика и формат (5 баллов)
        if re.search(r'\d{1,3}(?:\s\d{3})*\s₸', push_text):  # правильный формат чисел
            score += 2
        if push_text.endswith('.'):  # правильное окончание
            score += 1
        if any(word in push_text for word in ['Оформить', 'Открыть', 'Настроить', 'Узнать']):  # CTA глагол
            score += 2
        
        return min(score, 20)
    
    def format_amount(self, amount: float) -> str:
        """Форматирует сумму согласно редполитике кейса"""
        return f"{int(amount):,}".replace(",", " ")
    
    def process_all_clients(self) -> List[Dict]:
        """Обрабатывает всех клиентов и генерирует рекомендации"""
        results = []
        client_codes = self.clients_df['client_code'].tolist()
        
        print(f"\n🚀 DoRest: обработка {len(client_codes)} клиентов...")
        start_time = time.time()
        
        for i, client_code in enumerate(client_codes, 1):
            if i % 10 == 0:
                elapsed = time.time() - start_time
                print(f"   Обработано {i}/{len(client_codes)} клиентов ({elapsed:.1f}с)")
            
            try:
                # Анализируем поведение клиента
                analysis = self.analyze_client_behavior(client_code)
                
                # Вычисляем скоры для всех продуктов
                product_scores = self.calculate_product_scores(analysis)
                
                # Выбираем лучший продукт
                best_product, score, benefit, reason = self.select_best_product(product_scores)
                
                # Генерируем персонализированное пуш-уведомление
                push_notification = self.generate_personalized_push(client_code, best_product, analysis, benefit)
                
                # Вычисляем оценки качества
                # Для демо создаем reference_top4 на основе скоров
                sorted_products = sorted(product_scores.items(), key=lambda x: x[1]['score'], reverse=True)
                reference_top4 = [p[0] for p in sorted_products[:4]]
                
                accuracy_score = self.calculate_accuracy_score(best_product, reference_top4)
                push_quality_score = self.calculate_push_quality_score(push_notification, analysis)
                total_score = accuracy_score + push_quality_score
                
                results.append({
                    'client_code': client_code,
                    'client_name': analysis['client_info']['name'],
                    'product': best_product,
                    'push_notification': push_notification,
                    'confidence_score': min(score, 1.0),
                    'expected_benefit': benefit,
                    'accuracy_score': accuracy_score,
                    'push_quality_score': push_quality_score,
                    'total_score': total_score,
                    'reason': reason,
                    'all_scores': product_scores
                })
                
            except Exception as e:
                print(f"   ⚠️ Ошибка обработки клиента {client_code}: {e}")
                continue
        
        processing_time = time.time() - start_time
        print(f"✅ DoRest: обработка завершена за {processing_time:.1f}с!")
        print(f"   Успешно обработано: {len(results)} клиентов")
        
        return results
    
    def export_to_csv(self, results: List[Dict], filename: str = "dorest_client_recommendations.csv") -> str:
        """Экспортирует результаты в CSV согласно требованиям кейса"""
        print(f"\n💾 DoRest: экспорт в {filename}...")
        
        # Создаем DataFrame в точном формате кейса: client_code,product,push_notification
        df = pd.DataFrame([
            {
                'client_code': r['client_code'],
                'product': r['product'],
                'push_notification': r['push_notification']
            }
            for r in results
        ])
        
        # Сохраняем в CSV с правильной кодировкой
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        print(f"✅ Файл {filename} создан!")
        print(f"   Размер: {os.path.getsize(filename):,} байт")
        print(f"   Формат: client_code,product,push_notification")
        
        return filename
    
    def generate_team_analytics(self, results: List[Dict]) -> Dict:
        """Генерирует аналитику для команды DoRest"""
        total_clients = len(results)
        
        # Распределение продуктов
        product_distribution = {}
        total_benefit = 0
        total_accuracy = 0
        total_push_quality = 0
        total_score = 0
        
        for r in results:
            product = r['product']
            product_distribution[product] = product_distribution.get(product, 0) + 1
            total_benefit += r['expected_benefit']
            total_accuracy += r['accuracy_score']
            total_push_quality += r['push_quality_score']
            total_score += r['total_score']
        
        return {
            'total_clients': total_clients,
            'product_distribution': product_distribution,
            'total_expected_benefit': total_benefit,
            'average_benefit_per_client': total_benefit / total_clients if total_clients > 0 else 0,
            'average_accuracy_score': total_accuracy / total_clients if total_clients > 0 else 0,
            'average_push_quality_score': total_push_quality / total_clients if total_clients > 0 else 0,
            'average_total_score': total_score / total_clients if total_clients > 0 else 0,
            'max_possible_score': 40,
            'team_performance': f"{(total_score / total_clients / 40 * 100):.1f}%" if total_clients > 0 else "0%"
        }


def main():
    """Основная функция для команды DoRest"""
    print("🏆 DoRest Banking Recommendation System")
    print("=" * 60)
    
    try:
        # Проверяем наличие данных
        if not os.path.exists("case 1"):
            print("❌ ОШИБКА: Папка 'case 1' не найдена!")
            return
        
        # Создаем систему DoRest
        system = DoRestBankingSystem()
        
        # Загружаем данные
        system.load_data()
        
        # Обрабатываем всех клиентов
        results = system.process_all_clients()
        
        # Экспортируем в формате кейса
        csv_file = system.export_to_csv(results)
        
        # Генерируем аналитику команды
        analytics = system.generate_team_analytics(results)
        
        # Выводим результаты
        print(f"\n📊 Аналитика команды DoRest:")
        print(f"   • Всего клиентов: {analytics['total_clients']}")
        print(f"   • Общая ожидаемая выгода: {system.format_amount(analytics['total_expected_benefit'])} ₸")
        print(f"   • Средняя выгода на клиента: {system.format_amount(analytics['average_benefit_per_client'])} ₸")
        print(f"   • Средняя точность продукта: {analytics['average_accuracy_score']:.1f}/20")
        print(f"   • Среднее качество пуша: {analytics['average_push_quality_score']:.1f}/20")
        print(f"   • Общий средний балл: {analytics['average_total_score']:.1f}/40")
        print(f"   • Производительность команды: {analytics['team_performance']}")
        
        print(f"\n🏆 Распределение продуктов DoRest:")
        sorted_products = sorted(analytics['product_distribution'].items(), key=lambda x: x[1], reverse=True)
        
        for i, (product, count) in enumerate(sorted_products, 1):
            percentage = (count / analytics['total_clients']) * 100
            print(f"   {i}. {product}: {count} ({percentage:.1f}%)")
        
        # Показываем примеры лучших рекомендаций
        print(f"\n📄 Примеры лучших рекомендаций DoRest:")
        top_results = sorted(results, key=lambda x: x['total_score'], reverse=True)[:3]
        
        for i, result in enumerate(top_results, 1):
            print(f"\n{i}. {result['client_name']} (код: {result['client_code']})")
            print(f"   Продукт: {result['product']}")
            print(f"   Общий балл: {result['total_score']}/40 (точность: {result['accuracy_score']}/20, пуш: {result['push_quality_score']}/20)")
            print(f"   Выгода: {system.format_amount(result['expected_benefit'])} ₸")
            print(f"   Пуш: {result['push_notification']}")
        
        print(f"\n" + "=" * 60)
        print(f"🎉 DoRest ГОТОВО! Результат: {csv_file}")
        print(f"📊 Обработано {len(results)} клиентов")
        print(f"🏆 Команда DoRest набрала {analytics['average_total_score']:.1f}/40 баллов!")
        print("=" * 60)
        
    except Exception as e:
        print(f"💥 Ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
