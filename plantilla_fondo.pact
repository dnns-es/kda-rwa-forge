;; -----------------------------------------------------------------------------
;;  {{MOD}}.pact  ·  Fases 1-2 (token + lista blanca + NAV + caja + dividendos)
;;
;;  {{SYM}} = token de un FONDO INMOBILIARIO tokenizado (RWA), prototipo de JUGUETE
;;  sobre testnet06 (fork comunitario de Kadena, chain 2). El/los local(es) se
;;  SIMULAN: su valor lo fija el admin (el "tasador"). Todo lo demas es real.
;;
;;  fungible-v2 con LISTA BLANCA on-chain: SOLO wallets aprobadas por el admin
;;  pueden RECIBIR/tener {{SYM}} (token transfer-restringido). El guard de whitelist
;;  se aplica dentro de transfer / transfer-create / mint.
;;
;;  Governance = keyset admin (la gestora del fondo). Esto es UPGRADEABLE a
;;  proposito: un fondo TIENE gestora; NO es "trustless" y se dice claro. [LEC4]
;;
;;  NAV (valor liquidativo por token) = (valor-inmuebles + caja-libre) / supply.
;;
;;  CAJA: cuenta de CUSTODIA del propio contrato (capability guard, dir c:...).
;;  Lleva KOB ({{STABLE}}, stablecoin de juguete que hace de kbUSDC). Nadie tiene
;;  la llave; el KOB solo se mueve por funciones del contrato. Saldo visible
;;  on-chain -> transparencia (estudio §6).
;;    - caja-libre (fund.caja) = dinero del FONDO (cuenta en el NAV).
;;    - KOB fisico en custodia = caja-libre + dividendos declarados no reclamados.
;;
;;  DIVIDENDOS: patron acumulador "dividendo-por-token" (acc-div-per-token) +
;;  checkpoint por cuenta + claim (pull). Robusto con el token cambiando de manos:
;;  se cristaliza el pendiente de cada cuenta ANTES de cada cambio de saldo, asi
;;  quien recibe tokens DESPUES de un dividendo no cobra ese dividendo. [LEC1] CEI.
;;
;;  Fases siguientes (NO en este fichero): redencion, voto.
;; -----------------------------------------------------------------------------

(namespace "{{NS}}")

(define-keyset "{{NS}}.{{MOD}}-admin" (read-keyset "admin"))

(module {{MOD}} GOVERNANCE
  @doc "{{SYM}}: token del fondo inmobiliario tokenizado (testnet06, juguete). \
       \fungible-v2 + lista blanca + NAV + mint-a-NAV + caja + dividendos."

  (implements fungible-v2)

  ;; ---- Governance: la gestora del fondo -------------------------------------
  ;; GOVERNANCE = cap de gobierno del modulo (autoriza los UPGRADES).
  ;; ADMIN      = cap de autorizacion de las ops de admin (whitelist, mint, caja,
  ;;              dividendos, tasacion). Se separa porque cuando el admin firma
  ;;              TAMBIEN {{STABLE}}.TRANSFER (deposito), su firma queda ACOTADA y
  ;;              el enforce-guard "a pelo" no la veria [G6]; firmando la cap ADMIN
  ;;              explicitamente, la firma acotada SI satisface el enforce.
  (defcap GOVERNANCE:bool ()
    (enforce-guard (keyset-ref-guard "{{NS}}.{{MOD}}-admin")))

  (defcap ADMIN:bool ()
    @doc "Autoriza las operaciones de admin. La firma el admin (su wallet)."
    (enforce-guard (keyset-ref-guard "{{NS}}.{{MOD}}-admin")))

  (defconst PREC:integer {{PREC}})
  (defconst FUND-KEY:string "state")

  ;; ---- Custodia de la caja (cuenta del modulo, sin llave humana) ------------
  (defcap CAJA:bool ()
    @doc "Protege el KOB en custodia: solo se mueve dentro de funciones del modulo."
    true)

  (defun caja-guard:guard () (create-capability-guard (CAJA)))
  (defun caja-account:string () (create-principal (caja-guard)))

  ;; ---- Tablas ---------------------------------------------------------------
  (defschema acct
    balance:decimal
    guard:guard
    div-checkpoint:decimal      ;; acc-div-per-token en la ultima cristalizacion
    div-unclaimed:decimal)      ;; dividendo ya cristalizado, aun sin cobrar
  (deftable accts:{acct})

  (defschema wl approved:bool)  ;; lista blanca: cuenta -> aprobada
  (deftable whitelist:{wl})

  (defschema fund-state
    valor-inmuebles:decimal     ;; tasacion (la fija el admin) - simulada
    caja:decimal                ;; KOB LIBRE del fondo (cuenta en el NAV)
    supply:decimal              ;; {{SYM}} en circulacion
    acc-div-per-token:decimal   ;; acumulador de dividendo por token (historico)
    redemption-open:bool        ;; Fase 3: liquidacion abierta
    redeem-price:decimal        ;; Fase 3: precio fijo de redencion (KOB/{{SYM}})
    raise-open:bool             ;; preventa (ronda de compra) abierta
    raise-target:decimal        ;; objetivo de la ronda (KOB a recaudar)
    raise-raised:decimal)       ;; recaudado en la ronda actual (KOB)
  (deftable fund:{fund-state})  ;; una sola fila, key FUND-KEY

  ;; ---- Voto (Fase 4) --------------------------------------------------------
  (defschema proposal
    description:string
    options:[string]
    deadline:time
    status:string)              ;; open | closed
  (deftable proposals:{proposal})

  (defschema ballot option:string weight:decimal)   ;; key "id|account" (evita doble voto)
  (deftable ballots:{ballot})

  (defschema tally-row weight:decimal)               ;; key "id|option"
  (deftable tally:{tally-row})

  ;; ---- Preventas (rondas de compra; una por local) -------------------------
  (defschema raise                                   ;; key = id de la preventa
    target:decimal          ;; objetivo a recaudar (KOB = precio del local)
    raised:decimal          ;; recaudado
    status:string           ;; open | closed
    created:time)
  (deftable raises:{raise})

  ;; ---- Eventos (libro de registros on-chain) --------------------------------
  (defcap MINT:bool (account:string amount:decimal value-in:decimal nav:decimal)
    @event true)
  (defcap WHITELIST:bool (account:string approved:bool)
    @event true)
  (defcap RENT-DEPOSIT:bool (from:string amount:decimal nota:string)
    @event true)
  (defcap EXPENSE:bool (to:string amount:decimal nota:string)
    @event true)
  (defcap BUY:bool (buyer:string amount-kob:decimal tokens:decimal nav:decimal)
    @event true)
  (defcap PROPERTY-BUY:bool (seller:string amount:decimal nota:string)
    @event true)
  (defcap BURN:bool (account:string amount:decimal)
    @event true)
  (defcap RAISE-OPEN:bool (id:string target:decimal)
    @event true)
  (defcap RAISE-CLOSE:bool (id:string raised:decimal)
    @event true)
  (defcap DIVIDEND:bool (amount:decimal per-token:decimal)
    @event true)
  (defcap CLAIM:bool (account:string amount:decimal)
    @event true)
  (defcap REDEEM-OPEN:bool (sale-value:decimal price:decimal)
    @event true)
  (defcap REDEEM:bool (account:string tokens:decimal payout:decimal)
    @event true)
  (defcap PROPOSAL:bool (id:string description:string deadline:time)
    @event true)
  (defcap VOTE:bool (id:string account:string option:string weight:decimal)
    @event true)

  ;; ---- Cap de titular (para firmar acotado: voto, redencion) ----------------
  (defcap OWNER:bool (account:string)
    (with-read accts account { "guard":= g } (enforce-guard g)))

  (defun now:time () (at 'block-time (chain-data)))

  ;; ---- Lectura robusta del estado del fondo (tolera fila legacy de Fase 1) --
  (defun get-fund:object{fund-state} ()
    @doc "Estado del fondo: valor-inmuebles, caja-libre, supply, acumulador div."
    (with-default-read fund FUND-KEY
      { "valor-inmuebles": 0.0, "caja": 0.0, "supply": 0.0, "acc-div-per-token": 0.0
      , "redemption-open": false, "redeem-price": 0.0
      , "raise-open": false, "raise-target": 0.0, "raise-raised": 0.0 }
      { "valor-inmuebles":= vi, "caja":= c, "supply":= s, "acc-div-per-token":= acc
      , "redemption-open":= ro, "redeem-price":= rp
      , "raise-open":= rao, "raise-target":= rat, "raise-raised":= rar }
      { "valor-inmuebles": vi, "caja": c, "supply": s, "acc-div-per-token": acc
      , "redemption-open": ro, "redeem-price": rp
      , "raise-open": rao, "raise-target": rat, "raise-raised": rar }))

  (defun get-supply:decimal () (at 'supply (get-fund)))
  (defun get-acc:decimal ()   (at 'acc-div-per-token (get-fund)))

  ;; ---- Lista blanca ---------------------------------------------------------
  (defun approved?:bool (account:string)
    (with-default-read whitelist account { "approved": false } { "approved":= a } a))

  (defun enforce-whitelisted:bool (account:string)
    (enforce (approved? account)
      (format "{{SYM}}: cuenta no aprobada (lista blanca): {}" [account])))

  (defun set-whitelist:string (account:string approved:bool)
    @doc "Admin aprueba (true) o revoca (false) una wallet para tener {{SYM}}."
    (with-capability (ADMIN)
      (write whitelist account { "approved": approved })
      (emit-event (WHITELIST account approved))
      (format "{{SYM}}: whitelist {} = {}" [account approved])))

  ;; ---- Contabilidad de dividendos (interno) ---------------------------------
  (defun account-exists?:bool (account:string)
    (with-default-read accts account { "balance": -1.0 } { "balance":= b } (>= b 0.0)))

  (defun ensure-account:string (account:string guard:guard)
    @doc "Crea la cuenta si no existe, con checkpoint = acumulador actual (asi no \
         \arrastra dividendos anteriores a su entrada)."
    (if (account-exists? account)
      "exists"
      (insert accts account
        { "balance": 0.0, "guard": guard
        , "div-checkpoint": (get-acc), "div-unclaimed": 0.0 })))

  (defun crystallize:string (account:string)
    @doc "Cristaliza el dividendo pendiente de la cuenta hasta el acumulador \
         \actual y fija su checkpoint. Se llama ANTES de cambiar su saldo."
    (let ((acc (get-acc)))
      (with-read accts account
        { "balance":= b, "div-checkpoint":= cp, "div-unclaimed":= u }
        (update accts account
          { "div-unclaimed": (+ u (* b (- acc cp)))
          , "div-checkpoint": acc }))))

  (defun pending-dividend:decimal (account:string)
    @doc "Dividendo cobrable por la cuenta (KOB), redondeado a la precision de KOB."
    (let ((acc (get-acc)))
      (with-default-read accts account
        { "balance": 0.0, "div-checkpoint": 0.0, "div-unclaimed": 0.0 }
        { "balance":= b, "div-checkpoint":= cp, "div-unclaimed":= u }
        (floor (+ u (* b (- acc cp))) ({{STABLE}}.precision)))))

  ;; ---- fungible-v2 ----------------------------------------------------------
  (defcap TRANSFER:bool (sender:string receiver:string amount:decimal)
    @managed amount TRANSFER-mgr
    (enforce (> amount 0.0) "{{SYM}}: amount must be > 0")
    (enforce (!= sender receiver) "{{SYM}}: sender cannot be receiver")
    (with-read accts sender { "guard":= g } (enforce-guard g)))

  (defun TRANSFER-mgr:decimal (managed:decimal requested:decimal)
    (let ((n (- managed requested)))
      (enforce (>= n 0.0) "{{SYM}}: TRANSFER quantity exceeded")
      n))

  (defun create-account:string (account:string guard:guard)
    (insert accts account
      { "balance": 0.0, "guard": guard
      , "div-checkpoint": (get-acc), "div-unclaimed": 0.0 })
    "Account created")

  (defun get-balance:decimal (account:string)
    (at 'balance (read accts account)))

  (defun details:object{fungible-v2.account-details} (account:string)
    (with-read accts account { "balance":= b, "guard":= g }
      { "account": account, "balance": b, "guard": g }))

  (defun precision:integer () PREC)

  (defun enforce-unit:bool (amount:decimal)
    (enforce (= amount (floor amount PREC)) "{{SYM}}: precision exceeded"))

  (defun rotate:string (account:string new-guard:guard)
    (with-read accts account { "guard":= g } (enforce-guard g))
    (update accts account { "guard": new-guard })
    "rotated")

  (defun transfer:string (sender:string receiver:string amount:decimal)
    (enforce-unit amount)
    (enforce-whitelisted receiver)                 ;; <-- LISTA BLANCA (receptor)
    (with-capability (TRANSFER sender receiver amount)
      ;; cristaliza dividendos de ambos ANTES de mover saldos (token cambia de manos)
      (crystallize sender)
      (crystallize receiver)
      (with-read accts sender { "balance":= bs }
        (enforce (>= bs amount) "{{SYM}}: insufficient funds")
        (update accts sender { "balance": (- bs amount) }))
      (with-read accts receiver { "balance":= br }
        (update accts receiver { "balance": (+ br amount) })))
    "transfer ok")

  (defun transfer-create:string
      (sender:string receiver:string receiver-guard:guard amount:decimal)
    (enforce-unit amount)
    (enforce-whitelisted receiver)                 ;; <-- LISTA BLANCA (receptor)
    (with-capability (TRANSFER sender receiver amount)
      (crystallize sender)
      (ensure-account receiver receiver-guard)
      (with-read accts receiver { "guard":= g }
        (enforce (= g receiver-guard) "{{SYM}}: guard mismatch"))
      (crystallize receiver)
      (with-read accts sender { "balance":= bs }
        (enforce (>= bs amount) "{{SYM}}: insufficient funds")
        (update accts sender { "balance": (- bs amount) }))
      (with-read accts receiver { "balance":= br }
        (update accts receiver { "balance": (+ br amount) })))
    "transfer-create ok")

  (defpact transfer-crosschain:string
      (sender:string receiver:string receiver-guard:guard target-chain:string amount:decimal)
    (step (enforce false "{{SYM}}: cross-chain not supported")))

  ;; ---- NAV ------------------------------------------------------------------
  (defun get-nav:decimal ()
    @doc "Valor liquidativo por token = (valor-inmuebles + caja-libre) / supply."
    (let ((f (get-fund)))
      (enforce (> (at 'supply f) 0.0) "{{SYM}}: supply is zero")
      (/ (+ (at 'valor-inmuebles f) (at 'caja f)) (at 'supply f))))

  (defun set-valor-inmuebles:string (nuevo:decimal)
    @doc "Admin (tasador simulado) fija el valor de los inmuebles."
    (with-capability (ADMIN)
      (enforce (>= nuevo 0.0) "{{SYM}}: valor >= 0")
      (update fund FUND-KEY { "valor-inmuebles": nuevo })
      (format "{{SYM}}: valor-inmuebles = {}" [nuevo])))

  ;; ---- Mint a NAV -----------------------------------------------------------
  (defun mint-at-nav:string (account:string guard:guard value-in:decimal)
    @doc "Admin emite {{SYM}} al meter un local de valor 'value-in'. \
         \tokens = value-in / NAV (o /1.0 en el primer mint, 1 {{SYM}} = 1$). \
         \El valor entra como valor-inmuebles: el NAV no cambia, nadie se diluye."
    (with-capability (ADMIN)
      (enforce (> value-in 0.0) "{{SYM}}: value-in > 0")
      (enforce (not (at 'redemption-open (get-fund))) "{{SYM}}: fondo en redencion")
      (enforce-whitelisted account)
      (let* ( (f      (get-fund))
              (s      (at 'supply f))
              (nav    (if (> s 0.0)
                        (/ (+ (at 'valor-inmuebles f) (at 'caja f)) s)
                        1.0))
              (tokens (floor (/ value-in nav) PREC)) )
        (enforce (> tokens 0.0) "{{SYM}}: tokens > 0 (value-in demasiado pequeno)")
        (ensure-account account guard)
        (with-read accts account { "guard":= g } (enforce (= g guard) "{{SYM}}: guard mismatch"))
        (crystallize account)                     ;; cristaliza antes de subir su saldo
        (with-read accts account { "balance":= b }
          (update accts account { "balance": (+ b tokens) }))
        (update fund FUND-KEY
          { "valor-inmuebles": (+ (at 'valor-inmuebles f) value-in)
          , "supply":          (+ s tokens) })
        (emit-event (MINT account tokens value-in nav))
        (format "{{SYM}}: minted {} a {} (nav {}, value-in {})" [tokens account nav value-in]))))

  ;; ---- Preventas (multi-ronda; una por local) -------------------------------
  (defun open-raise:string (id:string target:decimal)
    @doc "Admin abre una preventa 'id' con objetivo 'target' KOB (precio del local). \
         \Los socios (whitelist) compran {{SYM}} hasta el 100%. Los datos del local \
         \(direccion, tipo, estado...) se guardan off-chain en el portal."
    (with-capability (ADMIN)
      (enforce (> target 0.0) "{{SYM}}: target > 0")
      (insert raises id
        { "target": target, "raised": 0.0, "status": "open", "created": (now) })
      (emit-event (RAISE-OPEN id target))
      (format "{{SYM}}: preventa {} abierta, objetivo {} KOB" [id target])))

  (defun reopen-raise:string (id:string target:decimal)
    @doc "Reabre una preventa que ya existe (p.ej. tras borrarla) con nuevo objetivo, \
         \reseteando lo recaudado a 0. Solo si no habia recaudado nada (raised=0)."
    (with-capability (ADMIN)
      (enforce (> target 0.0) "{{SYM}}: target > 0")
      (with-read raises id { "raised":= rar }
        (enforce (= rar 0.0) "{{SYM}}: esa preventa ya tiene dinero recaudado")
        (update raises id { "target": target, "raised": 0.0, "status": "open" })
        (emit-event (RAISE-OPEN id target))
        (format "{{SYM}}: preventa {} reabierta, objetivo {} KOB" [id target]))))

  (defun close-raise:string (id:string)
    @doc "Admin cierra una preventa."
    (with-capability (ADMIN)
      (with-read raises id { "raised":= rar }
        (update raises id { "status": "closed" })
        (emit-event (RAISE-CLOSE id rar))
        (format "{{SYM}}: preventa {} cerrada, recaudado {} KOB" [id rar]))))

  (defun get-raise:object (id:string) (+ { "id": id } (read raises id)))
  (defun list-raises:[object] ()
    @doc "Todas las preventas (para el portal)."
    (map (lambda (k:string) (+ { "id": k } (read raises k))) (keys raises)))

  ;; ---- Compra primaria (crowdfunding): socio paga KOB, recibe {{SYM}} -----------
  (defun buy-shares:string (buyer:string guard:guard id:string amount-kob:decimal)
    @doc "El socio paga KOB (a la caja) por la preventa 'id' y se le mintan {{SYM}} a \
         \NAV. Solo con la preventa abierta y sin pasar del objetivo. Sube caja y \
         \supply a la vez -> NAV constante. Firma [coin.GAS, {{STABLE}}.TRANSFER]."
    (enforce-whitelisted buyer)
    (enforce (> amount-kob 0.0) "{{SYM}}: amount > 0")
    (let ((f (get-fund)))
      (enforce (not (at 'redemption-open f)) "{{SYM}}: fondo en redencion")
      (with-read raises id { "target":= rat, "raised":= rar, "status":= st }
        (enforce (= st "open") "{{SYM}}: preventa cerrada")
        (enforce (<= (+ rar amount-kob) rat) "{{SYM}}: supera el objetivo de la preventa")
        (let* ( (s      (at 'supply f))
                (nav    (if (> s 0.0) (/ (+ (at 'valor-inmuebles f) (at 'caja f)) s) 1.0))
                (tokens (floor (/ amount-kob nav) PREC)) )
          (enforce (> tokens 0.0) "{{SYM}}: importe demasiado pequeno")
          ({{STABLE}}.transfer-create buyer (caja-account) (caja-guard) amount-kob)
          (ensure-account buyer guard)
          (with-read accts buyer { "guard":= g } (enforce (= g guard) "{{SYM}}: guard mismatch"))
          (crystallize buyer)
          (with-read accts buyer { "balance":= b } (update accts buyer { "balance": (+ b tokens) }))
          (update fund FUND-KEY
            { "caja": (+ (at 'caja f) amount-kob), "supply": (+ s tokens) })
          (let ((nuevo-rar (+ rar amount-kob)))
            (update raises id
              { "raised": nuevo-rar, "status": (if (< nuevo-rar rat) "open" "closed") }))
          (emit-event (BUY buyer amount-kob tokens nav))
          (format "{{SYM}}: {} compra {} {{SYM}} por {} KOB (nav {})" [buyer tokens amount-kob nav])))))

  ;; ---- Compra del inmueble (admin saca KOB de la caja) ----------------------
  (defun acquire-property:string (seller:string amount:decimal nota:string)
    @doc "Admin compra un inmueble: paga al vendedor con KOB de la caja y sube \
         \valor-inmuebles. Cambia dinero por ladrillo -> NAV constante. CEI."
    (with-capability (ADMIN)
      (enforce (> amount 0.0) "{{SYM}}: amount > 0")
      (let* ( (f (get-fund)) (c (at 'caja f)) )
        (enforce (<= amount c) "{{SYM}}: caja insuficiente para comprar")
        (update fund FUND-KEY
          { "caja": (- c amount), "valor-inmuebles": (+ (at 'valor-inmuebles f) amount) })
        (with-capability (CAJA)
          (install-capability ({{STABLE}}.TRANSFER (caja-account) seller amount))
          ({{STABLE}}.transfer-create (caja-account) seller (read-keyset "seller-guard") amount))
        (emit-event (PROPERTY-BUY seller amount nota))
        (format "{{SYM}}: inmueble comprado por {} KOB a {} ({})" [amount seller nota]))))

  ;; ---- Burn de admin (correccion / reinicio) --------------------------------
  (defun admin-burn:string (account:string amount:decimal)
    @doc "Admin quema {{SYM}} de una cuenta (corregir/reiniciar): baja balance y supply."
    (with-capability (ADMIN)
      (enforce (> amount 0.0) "{{SYM}}: amount > 0")
      (crystallize account)
      (with-read accts account { "balance":= b }
        (enforce (>= b amount) "{{SYM}}: saldo insuficiente")
        (update accts account { "balance": (- b amount) }))
      (update fund FUND-KEY { "supply": (- (get-supply) amount) })
      (emit-event (BURN account amount))
      (format "{{SYM}}: quemados {} {{SYM}} de {}" [amount account])))

  ;; ---- Caja: deposito de alquiler (admin) -----------------------------------
  (defun deposit-rent:string (from:string amount:decimal nota:string)
    @doc "Admin ingresa KOB (alquiler cobrado) en la custodia, con nota de origen \
         \(doble contabilidad). Sube la caja-libre del fondo -> sube el NAV. \
         \El 'from' firma {{STABLE}}.TRANSFER a la custodia."
    (with-capability (ADMIN)
      (enforce (> amount 0.0) "{{SYM}}: amount > 0")
      ;; KOB es NUESTRO token de confianza (no un modref del usuario) -> sin reentrada.
      ({{STABLE}}.transfer-create from (caja-account) (caja-guard) amount)
      (update fund FUND-KEY { "caja": (+ (at 'caja (get-fund)) amount) })
      (emit-event (RENT-DEPOSIT from amount nota))
      (format "{{SYM}}: deposito {} KOB (origen: {})" [amount nota])))

  ;; ---- Gastos (admin saca KOB de la caja) -----------------------------------
  (defun pay-expense:string (to:string amount:decimal nota:string)
    @doc "Admin paga un gasto del fondo (IBI, comunidad, seguro, reparaciones...): \
         \saca KOB de la caja-libre a 'to' -> baja el NAV. CEI: baja la caja ANTES \
         \de la transferencia externa. 'to' se crea si no existe (guard read-keyset payee)."
    (with-capability (ADMIN)
      (enforce (> amount 0.0) "{{SYM}}: amount > 0")
      (let* ( (f (get-fund)) (c (at 'caja f)) )
        (enforce (<= amount c) "{{SYM}}: amount excede la caja-libre")
        (update fund FUND-KEY { "caja": (- c amount) })
        (with-capability (CAJA)
          (install-capability ({{STABLE}}.TRANSFER (caja-account) to amount))
          ({{STABLE}}.transfer-create (caja-account) to (read-keyset "payee") amount))
        (emit-event (EXPENSE to amount nota))
        (format "{{SYM}}: gasto {} KOB a {} ({})" [amount to nota]))))

  ;; ---- Dividendos -----------------------------------------------------------
  (defun distribute-dividend:string (amount:decimal)
    @doc "Admin reparte 'amount' KOB de la caja-libre entre los holders (pull). \
         \NO mueve KOB (ya esta en custodia): reclasifica caja-libre -> reservado \
         \y sube el acumulador. Deja SIEMPRE colchon: enforce amount <= caja-libre."
    (with-capability (ADMIN)
      (enforce (> amount 0.0) "{{SYM}}: amount > 0")
      (let* ( (f (get-fund)) (c (at 'caja f)) (s (at 'supply f)) )
        (enforce (not (at 'redemption-open f)) "{{SYM}}: fondo en redencion")
        (enforce (> s 0.0) "{{SYM}}: no hay supply")
        (enforce (<= amount c) "{{SYM}}: amount excede la caja-libre (deja colchon)")
        (let ((per (/ amount s)))
          (update fund FUND-KEY
            { "caja": (- c amount)
            , "acc-div-per-token": (+ (at 'acc-div-per-token f) per) })
          (emit-event (DIVIDEND amount per))
          (format "{{SYM}}: dividendo {} KOB repartido ({} por token)" [amount per])))))

  (defun claim-dividend:string (account:string)
    @doc "Paga a 'account' su dividendo pendiente en KOB desde la custodia. \
         \Permissionless (el dinero SOLO va al titular). CEI: pone unclaimed a 0 \
         \ANTES de la transferencia externa. [LEC1]"
    (crystallize account)
    (with-read accts account { "div-unclaimed":= u, "guard":= g }
      (let ((payout (floor u ({{STABLE}}.precision))))
        (enforce (> payout 0.0) "{{SYM}}: nada que cobrar")
        ;; EFFECT primero: descuenta lo pagado (deja el polvo de redondeo como pendiente)
        (update accts account { "div-unclaimed": (- u payout) })
        ;; INTERACTION: paga desde la custodia
        (with-capability (CAJA)
          (install-capability ({{STABLE}}.TRANSFER (caja-account) account payout))
          ({{STABLE}}.transfer-create (caja-account) account g payout))
        (emit-event (CLAIM account payout))
        (format "{{SYM}}: cobrado {} KOB a {}" [payout account]))))

  ;; ---- Lecturas para el libro de cuentas ------------------------------------
  (defun caja-kob:decimal ()
    @doc "KOB fisico en la custodia (caja-libre + dividendos no reclamados)."
    ({{STABLE}}.get-balance (caja-account)))

  (defun get-account:object (account:string)
    @doc "Vista de una cuenta para el portal (saldo {{SYM}} + dividendo pendiente)."
    (with-default-read accts account
      { "balance": 0.0, "div-unclaimed": 0.0 }
      { "balance":= b }
      { "account": account, "balance": b, "pending-dividend": (pending-dividend account) }))

  (defun list-whitelist:[object] ()
    @doc "Todas las wallets de la lista blanca con su estado (para el panel admin)."
    (map (lambda (a:string) { "account": a, "approved": (approved? a) }) (keys whitelist)))

  ;; ---- Redencion / liquidacion (Fase 3) -------------------------------------
  (defun open-redemption:string (from:string sale-value:decimal)
    @doc "Admin liquida: ingresa el precio de venta (KOB) a la custodia y fija el \
         \precio fijo = (venta + caja-libre) / supply. Igual para todos, sin importar \
         \el orden. El 'from' firma [{{NS}}.{{MOD}}.ADMIN, {{STABLE}}.TRANSFER]."
    (with-capability (ADMIN)
      (enforce (> sale-value 0.0) "{{SYM}}: sale-value > 0")
      (let* ( (f (get-fund)) (s (at 'supply f)) (c (at 'caja f)) )
        (enforce (> s 0.0) "{{SYM}}: no hay supply")
        (enforce (not (at 'redemption-open f)) "{{SYM}}: redencion ya abierta")
        ({{STABLE}}.transfer-create from (caja-account) (caja-guard) sale-value)
        (let ((price (floor (/ (+ sale-value c) s) ({{STABLE}}.precision))))
          (update fund FUND-KEY { "redemption-open": true, "redeem-price": price })
          (emit-event (REDEEM-OPEN sale-value price))
          (format "{{SYM}}: redencion abierta a {} KOB/{{SYM}}" [price])))))

  (defun redeem:string (account:string)
    @doc "El titular quema TODOS sus {{SYM}} y cobra a precio fijo desde la custodia. \
         \CEI: quema + baja supply ANTES de pagar. Los dividendos pendientes siguen \
         \cobrables aparte con claim-dividend."
    (with-capability (OWNER account)
      (let ((f (get-fund)))
        (enforce (at 'redemption-open f) "{{SYM}}: redencion no abierta")
        (crystallize account)
        (with-read accts account { "balance":= bal, "guard":= g }
          (enforce (> bal 0.0) "{{SYM}}: sin {{SYM}}")
          (let ((payout (floor (* bal (at 'redeem-price f)) ({{STABLE}}.precision))))
            ;; EFFECTS primero (CEI): quema y baja supply antes de la transferencia
            (update accts account { "balance": 0.0 })
            (update fund FUND-KEY { "supply": (- (at 'supply f) bal) })
            (with-capability (CAJA)
              (install-capability ({{STABLE}}.TRANSFER (caja-account) account payout))
              ({{STABLE}}.transfer-create (caja-account) account g payout))
            (emit-event (REDEEM account bal payout))
            (format "{{SYM}}: redimidos {} {{SYM}} por {} KOB" [bal payout]))))))

  ;; ---- Voto (Fase 4): 1 {{SYM}} = 1 voto ----------------------------------------
  (defun create-proposal:string (id:string description:string options:[string] deadline:time)
    @doc "Admin abre una propuesta con sus opciones y plazo."
    (with-capability (ADMIN)
      (enforce (> (length options) 1) "{{SYM}}: >= 2 opciones")
      (insert proposals id
        { "description": description, "options": options
        , "deadline": deadline, "status": "open" })
      (emit-event (PROPOSAL id description deadline))
      (format "{{SYM}}: propuesta {} abierta" [id])))

  (defun close-proposal:string (id:string)
    (with-capability (ADMIN)
      (update proposals id { "status": "closed" })
      (format "{{SYM}}: propuesta {} cerrada" [id])))

  (defun vote:string (id:string account:string option:string)
    @doc "El titular vota con peso = su saldo {{SYM}} (snapshot al votar). Un voto por \
         \cuenta y propuesta. Firma acotada a {{NS}}.{{MOD}}.OWNER."
    (with-capability (OWNER account)
      (with-read proposals id { "status":= st, "deadline":= dl, "options":= opts }
        (enforce (= st "open") "{{SYM}}: propuesta cerrada")
        (enforce (<= (now) dl) "{{SYM}}: plazo vencido")
        (enforce (contains option opts) "{{SYM}}: opcion invalida")
        (with-read accts account { "balance":= w }
          (enforce (> w 0.0) "{{SYM}}: sin {{SYM}} para votar")
          (let ((bkey (format "{}|{}" [id account])))
            (with-default-read ballots bkey { "option": "" } { "option":= prev }
              (enforce (= prev "") "{{SYM}}: ya votaste"))
            (insert ballots bkey { "option": option, "weight": w })
            (let ((tkey (format "{}|{}" [id option])))
              (with-default-read tally tkey { "weight": 0.0 } { "weight":= tw }
                (write tally tkey { "weight": (+ tw w) }))))
          (emit-event (VOTE id account option w))
          (format "{{SYM}}: voto de {} a '{}' con {} {{SYM}}" [account option w])))))

  (defun get-proposal:object (id:string)
    (read proposals id))

  (defun get-tally:decimal (id:string option:string)
    (with-default-read tally (format "{}|{}" [id option]) { "weight": 0.0 }
      { "weight":= w } w))
)

;; create-table solo en el PRIMER deploy; los upgrades pasan data {"upgrade": true}.
;; (Fase 2 NO migra: get-fund usa with-default-read, tolera la fila de 3 campos.)
(if (try false (read-msg "upgrade"))
  ;; upgrade: crea SOLO las tablas nuevas de voto si se pasa data {"init-vote-tables":true}
  (if (try false (read-msg "init-raises"))
    [ (create-table raises) ]
    ["upgrade: sin cambios de esquema"])
  ;; primer deploy (fresco): crea todo
  [ (create-table accts)
    (create-table whitelist)
    (create-table fund)
    (create-table proposals)
    (create-table ballots)
    (create-table tally)
    (create-table raises)
    (insert fund FUND-KEY
      { "valor-inmuebles": 0.0, "caja": 0.0, "supply": 0.0, "acc-div-per-token": 0.0
      , "redemption-open": false, "redeem-price": 0.0
      , "raise-open": false, "raise-target": 0.0, "raise-raised": 0.0 }) ])
