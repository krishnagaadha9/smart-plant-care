import { plantName } from './care.js'

export default function PlantPhoto({ plant, small = false }) {
  const shape = small ? 'h-24 w-18 shrink-0 rounded-lg' : 'aspect-3/4 w-full'
  if (plant.photo_url) {
    return (
      <img
        src={plant.photo_url}
        alt={`${plantName(plant)}, plant ${plant.id}`}
        loading="lazy"
        className={`${shape} bg-sage-100 ${small ? 'object-cover' : 'object-contain'}`}
      />
    )
  }
  return (
    <div className={`${shape} grid place-content-center bg-sage-100 text-center text-moss`}>
      <span className={`font-display font-semibold ${small ? 'text-2xl' : 'text-5xl'}`}>{plant.id}</span>
      <span className={small ? 'text-xs' : 'mt-1'}>{small ? 'No photo' : 'Photo not added yet'}</span>
    </div>
  )
}
