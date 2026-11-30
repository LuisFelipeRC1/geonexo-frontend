# Status

Atualizado em 2026-11-30.

- `app.py` executa no mesmo processo o pacote científico `geonexo-engine` do backend, em CPU, sem API separada.
- O Model ID padrão é `LuisFelipeRC/geonexo-models`; pesos, metadata e métricas são carregados por revisão imutável e cacheados.
- Atualização pode ser verificada pelo botão na barra lateral; branch `main` é revalidada pelo cache a cada 30 minutos.
- UI permite selecionar poço/intervalo, visualizar camadas, explorar candidatos e executar GeoNexo Lab.
- Testes de configuração/cache de catálogo e workflow CI adicionados.
- Bundle publicado e validado no Model Hub; app inicia com o modelo remoto e passou nos modos de inferência e Lab pelo AppTest.
- Streamlit conectado pelo usuário; falta apenas clicar Deploy e validar a URL pública.
