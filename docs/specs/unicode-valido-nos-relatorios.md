# Unicode válido em relatórios

Caracteres Unicode incompletos nos campos usados na vistoria devem ser rejeitados antes da exportação.

- A CLI informa o problema com código 2, sem traceback nem relatório parcial.
- A validação vale para JSON detalhado, CSV e totais. Campos não utilizados com `--sem-links` continuam opcionais.
- Acentos válidos e caracteres fora do plano básico são preservados. A ordenação, a consolidação de acentos e os formatos válidos não mudam.
