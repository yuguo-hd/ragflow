import type { ChangeEvent } from 'react';
import { useFormContext } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';

export function OversizeChunkFields() {
  const { control } = useFormContext();
  const { t } = useTranslation();
  const fields = [
    {
      name: 'oversize_chunk_factor',
      label: t('knowledgeConfiguration.oversizeChunkFactor'),
      description: t('knowledgeConfiguration.oversizeChunkFactorDescription'),
      min: 1,
    },
    {
      name: 'oversize_overlap_ratio',
      label: t('knowledgeConfiguration.oversizeOverlapRatio'),
      description: t('knowledgeConfiguration.oversizeOverlapRatioDescription'),
      min: 0,
    },
  ];

  return fields.map(({ name, label, description, min }) => (
    <FormField
      key={name}
      control={control}
      name={`parser_config.${name}`}
      render={({ field }) => {
        function handleChange(event: ChangeEvent<HTMLInputElement>) {
          field.onChange(event.currentTarget.valueAsNumber);
        }

        return (
          <FormItem>
            <FormLabel>{label}</FormLabel>
            <FormControl>
              <Input
                {...field}
                type="number"
                min={min}
                step="any"
                value={Number.isFinite(field.value) ? field.value : ''}
                onChange={handleChange}
              />
            </FormControl>
            <FormDescription>{description}</FormDescription>
            <FormMessage />
          </FormItem>
        );
      }}
    />
  ));
}
