#!/usr/bin/env python3
"""
🏦 DoRest FastAPI Application
Веб-интерфейс для системы банковских рекомендаций команды DoRest
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import uvicorn
import os
import json
from dorest_banking_system import DoRestBankingSystem

# Создаем приложение FastAPI
app = FastAPI(
    title="🏦 DoRest Banking Recommendation System",
    description="""
    Персонализированная система банковских рекомендаций команды DoRest
    
    ## Функции:
    - Анализ поведения клиентов по данным за 3 месяца
    - Точный расчет выгоды по каждому продукту
    - Персонализированные пуш-уведомления с соблюдением TOV
    - Система оценки точности и качества (до 40 баллов)
    - Демонстрация пуш-уведомлений на экране телефона
    """,
    version="2.0.0"
)

# Настраиваем шаблоны
templates = Jinja2Templates(directory="templates")

# Глобальная система DoRest
dorest_system = None

# LLM интеграция удалена - используем только шаблоны

def get_system():
    """Получает инициализированную систему DoRest"""
    global dorest_system
    if dorest_system is None:
        dorest_system = DoRestBankingSystem()
        dorest_system.load_data()
    return dorest_system

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Главная страница DoRest"""
    return templates.TemplateResponse("dorest_interface.html", {"request": request})

@app.get("/api/data/summary")
async def get_data_summary():
    """Получить сводку по данным"""
    try:
        system = get_system()
        
        return {
            "total_clients": len(system.clients_df),
            "total_transactions": len(system.transactions_df),
            "total_transfers": len(system.transfers_df),
            "data_period": "3 месяца",
            "team_name": "DoRest",
            "system_version": "2.0.0"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/recommendations/client/{client_code}")
async def get_client_recommendation(client_code: int):
    """Получить рекомендацию для конкретного клиента"""
    try:
        system = get_system()
        
        # Проверяем существование клиента
        if client_code not in system.clients_df['client_code'].values:
            raise HTTPException(status_code=404, detail=f"Клиент {client_code} не найден")
        
        # Анализируем клиента
        analysis = system.analyze_client_behavior(client_code)
        
        # Вычисляем скоры для всех продуктов
        product_scores = system.calculate_product_scores(analysis)
        
        # Выбираем лучший продукт
        best_product, score, benefit, reason = system.select_best_product(product_scores)
        
        # Генерируем пуш-уведомление
        push_notification = system.generate_personalized_push(client_code, best_product, analysis, benefit)
        
        # Вычисляем оценки качества
        sorted_products = sorted(product_scores.items(), key=lambda x: x[1]['score'], reverse=True)
        reference_top4 = [p[0] for p in sorted_products[:4]]
        
        accuracy_score = system.calculate_accuracy_score(best_product, reference_top4)
        push_quality_score = system.calculate_push_quality_score(push_notification, analysis)
        total_score = accuracy_score + push_quality_score
        
        # Конвертируем все данные в JSON-совместимый формат
        client_info = analysis['client_info']
        
        return {
            "client_code": int(client_code),
            "client_name": str(client_info['name']),
            "client_status": str(client_info['status']),
            "client_age": int(client_info['age']),
            "client_city": str(client_info['city']),
            "balance": float(client_info['avg_monthly_balance_KZT']),
            "recommended_product": str(best_product),
            "confidence_score": float(min(score, 1.0)),
            "expected_benefit": float(benefit),
            "push_notification": str(push_notification),
            "accuracy_score": int(accuracy_score),
            "push_quality_score": int(push_quality_score),
            "total_score": int(total_score),
            "max_score": 40,
            "reason": str(reason),
            "analysis": {
                "total_spending": float(analysis['total_spending']),
                "monthly_avg_spending": float(analysis['monthly_avg_spending']),
                "transaction_count": int(analysis['transaction_count']),
                "unique_categories": int(analysis['unique_categories']),
                "top_categories": {str(k): float(v) for k, v in analysis['top_categories'].items()},
                "fx_activity": bool(analysis['fx_activity']),
                "has_loans": bool(analysis['has_loans']),
                "has_salary": bool(analysis['has_salary']),
                "travel_spending": float(analysis['travel_spending']),
                "online_spending": float(analysis['online_spending']),
                "premium_spending": float(analysis['premium_spending'])
            },
            "all_product_scores": {
                str(product): {
                    "score": float(data['score']),
                    "benefit": float(data['benefit']),
                    "reason": str(data['reason'])
                }
                for product, data in product_scores.items()
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/recommendations/bulk")
async def get_bulk_recommendations():
    """Получить рекомендации для всех клиентов"""
    try:
        system = get_system()
        
        # Обрабатываем всех клиентов
        results = system.process_all_clients()
        
        # Конвертируем в JSON-совместимый формат
        return {
            "total_processed": len(results),
            "processing_time": "быстро",
            "results": [
                {
                    "client_code": int(r['client_code']),
                    "client_name": str(r['client_name']),
                    "product": str(r['product']),
                    "push_notification": str(r['push_notification']),
                    "confidence_score": float(r['confidence_score']),
                    "expected_benefit": float(r['expected_benefit']),
                    "accuracy_score": int(r['accuracy_score']),
                    "push_quality_score": int(r['push_quality_score']),
                    "total_score": int(r['total_score']),
                    "reason": str(r['reason'])
                }
                for r in results
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/summary")
async def get_analytics():
    """Получить аналитику DoRest"""
    try:
        system = get_system()
        
        # Получаем результаты
        results = system.process_all_clients()
        
        # Генерируем аналитику
        analytics = system.generate_team_analytics(results)
        
        return {
            "total_clients": int(analytics['total_clients']),
            "product_distribution": {str(k): int(v) for k, v in analytics['product_distribution'].items()},
            "total_expected_benefit": float(analytics['total_expected_benefit']),
            "average_benefit_per_client": float(analytics['average_benefit_per_client']),
            "average_accuracy_score": float(analytics['average_accuracy_score']),
            "average_push_quality_score": float(analytics['average_push_quality_score']),
            "average_total_score": float(analytics['average_total_score']),
            "max_possible_score": int(analytics['max_possible_score']),
            "team_performance": str(analytics['team_performance']),
            "team_name": "DoRest"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/export/csv")
async def export_csv():
    """Экспорт рекомендаций в формате кейса"""
    try:
        system = get_system()
        
        # Получаем все рекомендации
        results = system.process_all_clients()
        
        # Экспортируем в формате кейса
        filename = system.export_to_csv(results, "dorest_recommendations_export.csv")
        
        # Возвращаем файл
        return FileResponse(
            path=filename,
            filename="dorest_client_recommendations.csv",
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=dorest_client_recommendations.csv"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/export/analytics")
async def export_analytics():
    """Экспорт полной аналитики DoRest"""
    try:
        system = get_system()
        
        # Получаем результаты
        results = system.process_all_clients()
        
        # Создаем расширенную аналитику
        import pandas as pd
        
        analytics_data = []
        
        # Добавляем информацию о каждом клиенте
        for r in results:
            analytics_data.append({
                'client_code': r['client_code'],
                'client_name': r['client_name'],
                'product': r['product'],
                'confidence_score': f"{r['confidence_score']:.1%}",
                'expected_benefit': f"{int(r['expected_benefit']):,} ₸",
                'accuracy_score': f"{r['accuracy_score']}/20",
                'push_quality_score': f"{r['push_quality_score']}/20",
                'total_score': f"{r['total_score']}/40",
                'push_notification': r['push_notification']
            })
        
        # Создаем DataFrame и сохраняем
        df = pd.DataFrame(analytics_data)
        filename = "dorest_full_analytics.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        # Возвращаем файл
        return FileResponse(
            path=filename,
            filename="dorest_full_analytics.csv",
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=dorest_full_analytics.csv"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/clients")
async def get_all_clients():
    """Получить список всех клиентов"""
    try:
        system = get_system()
        
        clients_list = []
        for _, client in system.clients_df.iterrows():
            clients_list.append({
                "client_code": int(client['client_code']),
                "name": str(client['name']),
                "status": str(client['status']),
                "age": int(client['age']),
                "city": str(client['city']),
                "avg_monthly_balance_KZT": float(client['avg_monthly_balance_KZT'])
            })
        
        return {
            "total_clients": len(clients_list),
            "clients": clients_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/products")
async def get_products():
    """Получить каталог продуктов DoRest"""
    system = get_system()
    
    products_info = []
    for product_name, product_data in system.products.items():
        products_info.append({
            "name": product_name,
            "benefits": product_data.get("benefits", "Выгодные условия"),
            "details": product_data
        })
    
    return {
        "total_products": len(products_info),
        "products": products_info
    }

# LLM статус endpoint удален - используем только шаблоны

if __name__ == "__main__":
    print("🚀 Запуск DoRest FastAPI сервера...")
    print("🌐 Веб-интерфейс: http://localhost:8000")
    print("📖 API документация: http://localhost:8000/docs")
    print("🏆 Команда: DoRest")
    
    uvicorn.run(
        "dorest_fastapi_app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["."],
        log_level="info"
    )
