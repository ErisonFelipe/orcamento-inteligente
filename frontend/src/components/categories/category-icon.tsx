import {
  Baby, Banknote, BookOpen, Briefcase, Bus, Car, CreditCard, Dumbbell, Fuel, Gift, HandCoins, HeartPulse, House,
  Landmark, PartyPopper, PawPrint, Pill, Plane, Receipt, Scissors, Shirt, ShoppingBag, ShoppingCart, Smartphone,
  Tv, Utensils, Wifi, Wrench, Zap, type LucideIcon,
} from "lucide-react"

import { cn } from "@/lib/utils"

/**
 * Ícone pelo começo de uma palavra do nome, sem acento. A primeira regra que
 * serve vence, então as mais específicas vêm antes.
 */
const RULES: [RegExp, LucideIcon][] = [
  [/\b(cartao|cartoes|fatura)/, CreditCard],
  [/\b(emprestimo|financiamento|divida|parcela|consorcio)/, HandCoins],
  [/\b(banco|bancari|tarifa|juros|investimento|poupanca)/, Landmark],
  [/\b(imposto|taxa|tribut|boleto)/, Receipt],
  [/\b(internet|wifi|provedor)/, Wifi],
  [/\b(luz|energia|eletric)/, Zap],
  [/\b(celular|telefon)/, Smartphone],
  [/\b(assinatura|streaming|tv)/, Tv],
  [/\b(moradia|casa|aluguel|condominio|habitacao|lar|agua|gas)\b/, House],
  [/\b(supermercado|mercado|feira|compras do mes)/, ShoppingCart],
  [/\b(aliment|restaurante|comida|lanche|refeic|delivery|padaria|bar\b|bares)/, Utensils],
  [/\b(combustivel|gasolina|posto)/, Fuel],
  [/\b(carro|veiculo|moto|automovel|estacionamento)/, Car],
  [/\b(transporte|onibus|uber|taxi|metro)/, Bus],
  [/\b(farmacia|remedio|medicament)/, Pill],
  [/\b(saude|medic|plano|dentista|hospital)/, HeartPulse],
  [/\b(academia|esporte)/, Dumbbell],
  [/\b(educacao|escola|curso|faculdade|livro|estudo)/, BookOpen],
  [/\b(viagem|viagens|ferias|passagem)/, Plane],
  [/\b(lazer|diversao|festa|cinema|entretenimento)/, PartyPopper],
  [/\b(filho|bebe|crianca)/, Baby],
  [/\b(pet|cachorro|gato|veterinari)/, PawPrint],
  [/\b(roupa|vestuario|calcado)/, Shirt],
  [/\b(beleza|cabelo|salao|barbe|cuidados)/, Scissors],
  [/\b(presente|doac|dizimo)/, Gift],
  [/\b(manutencao|reforma|conserto|oficina)/, Wrench],
  [/\b(salario|renda|receita|pagamento)/, Banknote],
  [/\b(trabalho|negocio|empresa|servico)/, Briefcase],
  [/\b(compra|loja|shopping)/, ShoppingBag],
]

function findIcon(name: string): LucideIcon | undefined {
  const plain = name.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  return RULES.find(([pattern]) => pattern.test(plain))?.[1]
}

type CategoryIconProps = { name: string; color: string; className?: string }

/** Selo da categoria, igual em todas as telas. Sem ícone para o nome, mostra a inicial. */
export function CategoryIcon({ name, color, className }: CategoryIconProps) {
  const Icon = findIcon(name)
  return (
    <span
      aria-hidden
      className={cn("flex shrink-0 items-center justify-center rounded-full font-bold", className)}
      style={{ backgroundColor: `color-mix(in srgb, ${color} 15%, transparent)`, color }}
    >
      {Icon ? <Icon className="size-1/2" /> : name.charAt(0).toUpperCase()}
    </span>
  )
}
