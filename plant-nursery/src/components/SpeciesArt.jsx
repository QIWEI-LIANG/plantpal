import PlantArt from './PlantArt'

const illustrations = import.meta.glob('../assets/species/*.svg', {
  eager: true,
  query: '?url',
  import: 'default',
})

export default function SpeciesArt({ scientific, type }) {
  const key = scientific?.toLowerCase().replaceAll(' ', '-')
  const source = illustrations[`../assets/species/${key}.svg`]
  return source ? (
    <img className="plant-art" src={source} alt="" aria-hidden="true" />
  ) : (
    <PlantArt type={type} />
  )
}
