<div align="center">

<a href="https://github.com/AlejandroDuron">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
    <img src="assets/banner-dark.svg" width="960" alt="Terminal animada: perfil de Alejandro Durón en YAML junto a un mapa de puntos que se transforma en sus proyectos">
  </picture>
</a>

<br>

<a href="https://github.com/AlejandroDuron">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=700&size=26&duration=2600&pause=900&color=E60012&center=true&vCenter=true&width=900&lines=Alejandro+Dur%C3%B3n+%E2%80%94+Fullstack+Developer;Backend+%7C+APIs+REST+%7C+Cloud+%7C+DevOps;React+%E2%80%A2+Next.js+%E2%80%A2+NestJS+%E2%80%A2+Laravel+%E2%80%A2+Flutter+%E2%80%A2+AWS;Ingenier%C3%ADa+de+Software+%40+ESEN+%F0%9F%87%B8%F0%9F%87%BB" alt="Alejandro Durón, Fullstack Developer">
</a>


**Jump to:** [🧭 whoami](#whoami) · [🧰 Stack](#stack) · [🚀 Proyectos](#proyectos) · [📫 Contacto](#contacto)

</div>

---

## <a name="whoami"></a>🧭 `$ whoami`

```yaml
nombre:     Alejandro Durón
ubicación:  San Salvador, El Salvador
estudios:   Ingeniería de Software — ESEN
rol:        Fullstack developer
idiomas:    [español, inglés]
me_gusta:   [APIs REST limpias, Arquitecturas distribuidas, AWS , IaC, patrones de diseño]
```

Me gusta traducir la lógica de negocio a código, con módulos bien separados, reglas de negocio explícitas, tests que sirvan de red de seguridad y documentación que alguien más pueda usar. Además, también me enfoco en el frontend, la app móvil o la infraestructura en la nube.

Fuera de clases estudio conceptos de diseño de arquitectura de aplicaciones y creo todo tipo de proyectos.

---

## <a name="stack"></a>🧰 `$ cat stack.yaml`

<div align="center">

<table>
  <tr>
    <td width="50%" valign="top"><code>├─ ⚙ backend:</code><br><br>
      <img src="https://skillicons.dev/icons?i=nodejs,nestjs,ts,php,laravel,python" alt="Node.js, NestJS, TypeScript, PHP, Laravel, Python"><br>
      <sub><code>Node.js · NestJS · TypeScript · PHP · Laravel · Python</code></sub>
    </td>
    <td width="50%" valign="top"><code>├─ ▣ datos:</code><br><br>
      <img src="https://skillicons.dev/icons?i=postgres,mysql,supabase,dynamodb" alt="PostgreSQL, MySQL, Supabase, DynamoDB"><br>
      <sub><code>PostgreSQL · MySQL · Supabase · DynamoDB · TypeORM · Eloquent</code></sub>
    </td>
  </tr>
  <tr>
    <td valign="top"><code>├─ ✦ frontend_mobile:</code><br><br>
      <img src="https://skillicons.dev/icons?i=react,nextjs,flutter,dart" alt="React, Next.js, Flutter, Dart"><br>
      <sub><code>React · Next.js · Flutter · Dart</code></sub>
    </td>
    <td valign="top"><code>╰─ ☁ cloud_devops:</code><br><br>
      <img src="https://skillicons.dev/icons?i=aws,terraform,docker,githubactions,git,postman" alt="AWS, Terraform, Docker, GitHub Actions, Git, Postman"><br>
      <sub><code>AWS · Terraform · Docker · GitHub Actions · Git · Postman</code></sub>
    </td>
  </tr>
</table>

</div>

---

## <a name="proyectos"></a>🚀 `$ ls ~/proyectos --destacados`

| Proyecto | Stack | De qué trata |
|---|---|---|
| 🌱 **[Strata Agroindustry Solutions](https://github.com/AlejandroDuron/strata-agroindustry-solutions)** | NestJS 11 · TypeScript · TypeORM · PostgreSQL · JWT · Swagger | API REST para fincas, cooperativas y agroexportadoras. Gestiona fincas, lotes, cultivos, insumos, ciclos productivos y cosechas, y saca reportes financieros reales de cada ciclo. Roles y permisos con JWT, tests unitarios y e2e, y documentación en Swagger. |
| 🚚 **FleetControl** · [backend](https://github.com/AlejandroDuron/proyecto-catedra-backend) · [frontend](https://github.com/AlejandroDuron/proyecto-catedra-backend-frontend) | Laravel · Sanctum · Spatie Permission · MySQL · Swagger · React · Vite · TanStack Query · Tailwind | Sistema de gestión de flotas vehiculares: vehículos, conductores, rutas, asignaciones, combustible y mantenimientos. API REST con roles (administrador, logística y conductor), Policies y documentación en Swagger, consumida por un frontend React desacoplado con TanStack Query. |
| ☁️ **[CloudShop Enterprise](https://github.com/Armando-J-Salgado/cloudshop-marketplace)** | AWS · Terraform · Lambda (Python) · DynamoDB · Cognito | E-commerce cloud-native, proyecto final de *Desarrollo de Software en la Nube I*. Frontend en S3 + CloudFront, API Gateway + Lambda, Cognito y WAF para seguridad, EventBridge + SES para eventos, CloudWatch para monitoreo y toda la infraestructura como código con CI/CD. |
| 🧩 **[Legacy Delivery — Refactor](https://github.com/ESEN-Software-Design-Patterns/project-refactor-AlejandroDuron)** | PHP 8.3 · Laravel 13 · Docker · PHPUnit | Refactor de un marketplace de delivery multi-vendor que funcionaba pero estaba mal diseñado. Apliqué Strategy (descuentos), State (estados de orden), Template Method (reportes), Chain of Responsibility (validación), Composite (combos), Facade (checkout), Adapter (pasarelas de pago), Command y Observer, manteniendo los tests en verde y documentando cada decisión en bitácoras. |
| 🐸 **[Habuu](https://github.com/AlejandroDuron/Habuu-habit-tracker)** | Flutter · Dart · Supabase · Gemini | App móvil para crear hábitos, marcarlos cada día y cuidar la racha, con una ranita que te acompaña. Patrón Repository con DataSources fake para probar sin internet, Supabase (Auth, RLS, Storage, Edge Functions), verificación de fotos con IA y recordatorios locales. Yo hice el Home, el Perfil, la subida y verificación de fotos y las animaciones de la rana. |

---

## 📊 `$ git log --stats`

<div align="center">
  <img src="https://github-readme-streak-stats.herokuapp.com?user=AlejandroDuron&theme=dark&ring=E60012&fire=E60012&currStreakLabel=E60012" alt="Racha de contribuciones" height="165">
</div>

---

## <a name="contacto"></a>📫 `$ connect --contacto`

<div align="center">


<a href="https://www.linkedin.com/in/alejandro-dur%C3%B3n">
  <img src="https://img.shields.io/badge/LinkedIn-E60012?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn">
</a>&nbsp;
<a href="mailto:20245274@esen.edu.com">
  <img src="https://img.shields.io/badge/Email-1a1a1a?style=for-the-badge&logo=gmail&logoColor=white" alt="Email">
</a>&nbsp;
<a href="https://github.com/AlejandroDuron">
  <img src="https://img.shields.io/badge/GitHub-1a1a1a?style=for-the-badge&logo=github&logoColor=white" alt="GitHub">
</a>

<sub><code>status: adquiriendo conocimiento siempre · 2027</code></sub>

</div>